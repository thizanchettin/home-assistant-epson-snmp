"""Check automatic profile selection for printers sharing an Epson sysObjectID."""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from custom_components.epson_snmp import profile_loader


class L3250DetectionTests(IsolatedAsyncioTestCase):
    async def test_auto_detection_requires_both_id_and_model(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        hass = SimpleNamespace(
            config=SimpleNamespace(path=root.joinpath),
            async_add_executor_job=asyncio.to_thread,
        )
        shared_id = "1.3.6.1.4.1.1248.1.1.2.1.3.5.69.69.80.83.50"
        for oid, name, expected in (
            (shared_id, "EPSON L3250 Series", "epson_l3250"),
            (shared_id, "epson l3250", "epson_l3250"),
            (shared_id, "SC-P900 Series", "generic"),
            (shared_id, "WF-7840 Series", "generic"),
            (shared_id, None, "generic"),
            ("1.3.6.1.4.1.999", "EPSON L3250 Series", "generic"),
        ):
            values = {"sysObjectID": oid, "prtGeneralPrinterName": name}
            with (
                self.subTest(oid=oid, name=name),
                patch.object(profile_loader, "_snmp_probe", return_value=values),
            ):
                selected = await profile_loader.resolve_profile_id_auto(
                    hass, host="printer", community="test", mp_model=1
                )
                self.assertEqual(selected, expected)
