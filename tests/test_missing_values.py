"""Missing SNMP values should trigger the profile's sensor default."""

from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import Mock

from pysnmp.proto.rfc1902 import Integer32, OctetString
from pysnmp.proto.rfc1905 import endOfMibView, noSuchInstance, noSuchObject

from custom_components.epson_snmp.coordinator import EpsonSnmpCoordinator
from custom_components.epson_snmp.profile_parser import SensorDef
from custom_components.epson_snmp.sensor import EpsonYamlSensor


class MissingValueTests(IsolatedAsyncioTestCase):
    async def test_missing_values_keep_their_position_and_use_the_default(self):
        coordinator = Mock(spec=EpsonSnmpCoordinator)
        coordinator._profile = SimpleNamespace(
            oids={"name": "1.2.3", "count": "1.2.4", "label": "1.2.5"}, supplies=None
        )
        coordinator.data = {}
        definition = SensorDef(
            key="name", name_suffix="Name", kind="str", source="name", default="Unnamed"
        )
        sensor = EpsonYamlSensor(
            coordinator, host="printer", name="Test", sensor_def=definition
        )

        for missing in (noSuchInstance, noSuchObject, endOfMibView):
            with self.subTest(missing=missing):
                coordinator._snmp_get_batch.return_value = [
                    missing,
                    Integer32(0),
                    OctetString(""),
                ]
                data = await EpsonSnmpCoordinator._async_update_data(coordinator)
                coordinator.data = data
                self.assertEqual(sensor.native_value, "Unnamed")
                self.assertEqual(data, {"name": None, "count": "0", "label": ""})
