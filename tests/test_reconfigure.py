"""Reconfigure an existing printer without changing its connection settings."""

from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import Mock

from homeassistant import config_entries
from voluptuous import Invalid

from custom_components.epson_snmp.config_flow import EpsonSnmpConfigFlow


class ReconfigureTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.entry = SimpleNamespace(
            entry_id="test",
            update_listeners=[],
            data={"host": "printer", "scan_interval": 15},
        )
        self.flow = EpsonSnmpConfigFlow()
        self.flow.hass = Mock()
        self.flow.context = {"source": "reconfigure", "entry_id": self.entry.entry_id}
        self.entries = self.flow.hass.config_entries
        self.entries.async_get_entry.return_value = self.entry

    async def test_initial_interval(self):
        form = await self.flow.async_step_user()
        schema = form["data_schema"]
        self.assertEqual(schema({"host": "printer"})["scan_interval"], 30)
        with self.assertRaises(Invalid):
            schema({"host": "printer", "scan_interval": 0})

    async def test_interval_form(self):
        form = await self.flow.async_step_reconfigure()
        schema = form["data_schema"]
        self.assertEqual(schema({}), {"scan_interval": 15})
        self.assertEqual(schema({"scan_interval": 5}), {"scan_interval": 5})
        with self.assertRaises(Invalid):
            schema({"scan_interval": 4})

    async def test_update_only_interval(self):
        result = await self.flow.async_step_reconfigure({"scan_interval": 60})
        self.assertEqual(result["reason"], "reconfigure_successful")
        self.assertEqual(
            self.entries.async_update_entry.call_args.kwargs["data"],
            {"host": "printer", "scan_interval": 60},
        )
        self.entries.async_schedule_reload.assert_called_once_with(self.entry.entry_id)

    async def test_unchanged_interval_skips_reload(self):
        self.entries.async_update_entry.return_value = False
        await self.flow.async_step_reconfigure({"scan_interval": 15})
        self.entries.async_schedule_reload.assert_not_called()

    async def test_removed_entry(self):
        self.entries.async_get_entry.return_value = None
        with self.assertRaises(config_entries.UnknownEntry):
            await self.flow.async_step_reconfigure()
