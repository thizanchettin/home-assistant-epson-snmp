"""Regression tests for profile I/O during setup and configuration."""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import get_ident
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from custom_components.epson_snmp import profile_loader
from custom_components.epson_snmp.config_flow import EpsonSnmpOptionsFlowHandler


class ProfileTests(IsolatedAsyncioTestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.hass = SimpleNamespace(
            config=SimpleNamespace(path=root.joinpath),
            async_add_executor_job=asyncio.to_thread,
        )
        overrides = root / "epson_snmp" / "profiles"
        overrides.mkdir(parents=True)
        (overrides / "custom.yaml").write_text("profile: {id: custom}")
        (overrides / "generic.yaml").write_text("profile: {id: generic, name: Custom}")
        loop_thread = get_ident()

        def off_loop(func):
            def checked(*args, **kwargs):
                self.assertNotEqual(get_ident(), loop_thread, func.__name__)
                return func(*args, **kwargs)

            return checked

        self.enterContext(patch.object(Path, "glob", off_loop(Path.glob)))
        self.enterContext(patch.object(Path, "exists", off_loop(Path.exists)))
        self.enterContext(
            patch.object(
                profile_loader, "load_yaml", off_loop(profile_loader.load_yaml)
            )
        )

    async def test_auto_detection(self):
        with patch.object(
            profile_loader,
            "_snmp_probe",
            return_value={
                "sysObjectID": "1.3.6.1.4.1.1248.1.1.2.1.3.5.69.69.80.83.50",
                "prtGeneralPrinterName": "EPSON L3250 Series",
            },
        ) as probe:
            selected = await profile_loader.resolve_profile_id_auto(
                self.hass, host="printer", community="test", mp_model=1
            )
        self.assertEqual(selected, "epson_l3250")
        probe.assert_awaited()

    async def test_options_and_override(self):
        flow = EpsonSnmpOptionsFlowHandler(SimpleNamespace(options={}))
        flow.hass = self.hass
        form = await flow.async_step_init()
        self.assertEqual(form["data_schema"]({}), {"profile": "auto"})
        selection = form["data_schema"]({"profile": "custom"})
        self.assertEqual((await flow.async_step_init(selection))["data"], selection)
        profile = await profile_loader.load_profile(self.hass, "generic")
        self.assertEqual(profile.meta.name, "Custom")

    async def test_missing_profile(self):
        with self.assertRaisesRegex(ValueError, "Profile not found: missing"):
            await profile_loader.load_profile(self.hass, "missing")
