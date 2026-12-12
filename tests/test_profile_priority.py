"""Profile priority breaks ties between qualifying detection scores."""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from custom_components.epson_snmp import profile_loader


class ProfilePriorityTests(IsolatedAsyncioTestCase):
    async def test_auto_detection(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        hass = SimpleNamespace(
            config=SimpleNamespace(path=root.joinpath),
            async_add_executor_job=asyncio.to_thread,
        )
        self.enterContext(
            patch.object(profile_loader, "_embedded_dir", return_value=root)
        )
        self.enterContext(
            patch.object(profile_loader, "_snmp_probe", return_value={"model": "Epson"})
        )

        def profile(name, score, priority, threshold=0):
            (root / f"{name}.yaml").write_text(f"""
profile: {{id: {name}, priority: {priority}}}
detection:
  probe: [{{key: model, oid: "1.2.3"}}]
  scoring:
    threshold: {threshold}
    rules:
      - when: {{key: model, op: exists}}
        score: {score}
""")

        # Each candidate specifies score, priority and an optional threshold.
        for first, second, expected in (
            ((10, 1), (10, 2), "second"),
            ((10, 2), (10, 1), "first"),
            ((10, 1), (10, 1), "first"),
            ((10, 1), (9, 100), "first"),
            ((9, 100), (10, -1), "second"),
            ((10, 1), (10, 100, 11), "first"),
            ((0, 1), (0, 100), "generic"),
        ):
            with self.subTest(first=first, second=second):
                profile("first", *first)
                profile("second", *second)
                selected = await profile_loader.resolve_profile_id_auto(
                    hass, host="printer", community="test", mp_model=1
                )
                self.assertEqual(selected, expected)
