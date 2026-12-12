"""Profile-defined percentages use two cached values instead of a single source."""

from types import SimpleNamespace
from unittest import TestCase

from custom_components.epson_snmp.profile_parser import parse_profile
from custom_components.epson_snmp.sensor import EpsonYamlSensor


class RatioPercentTests(TestCase):
    def setUp(self):
        profile = parse_profile(
            {
                "profile": {"id": "test"},
                "sources": {"used": {"oid": "1.2.3"}, "total": {"oid": "1.2.4"}},
                "sensors": [
                    {
                        "key": "usage",
                        "name_suffix": "Usage",
                        "kind": "ratio_percent",
                        "numerator": "used",
                        "denominator": "total",
                        "unit": "%",
                    }
                ],
            }
        )
        self.coordinator = SimpleNamespace(data={})
        self.sensor = EpsonYamlSensor(
            self.coordinator, host="printer", name="Test", sensor_def=profile.sensors[0]
        )

    def test_percentage_tracks_coordinator_updates(self):
        self.coordinator.data = {"used": "25", "total": "200"}
        self.assertEqual(self.sensor.native_value, 12.5)
        self.coordinator.data = {"used": "0", "total": "200"}
        self.assertEqual(self.sensor.native_value, 0)
        self.coordinator.data = {"used": "1", "total": "3"}
        self.assertEqual(self.sensor.native_value, 33.33)

    def test_invalid_ratio_is_unknown(self):
        for data in (
            {"used": "1"},
            {"total": "2"},
            {"used": "bad", "total": "2"},
            {"used": "1", "total": "0"},
            {"used": "1", "total": "-1"},
            {"used": "nan", "total": "2"},
            {"used": "1", "total": "inf"},
        ):
            with self.subTest(data=data):
                self.coordinator.data = data
                self.assertIsNone(self.sensor.native_value)
