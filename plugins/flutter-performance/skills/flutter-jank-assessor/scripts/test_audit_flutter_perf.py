#!/usr/bin/env python3
"""Unit tests for audit_flutter_perf.py."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import audit_flutter_perf as auditor


class AuditFlutterPerfTests(unittest.TestCase):
    def _write(self, root: Path, rel: str, content: str) -> None:
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def test_flags_sync_io_in_main_and_build_plus_blocking_awaits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(
                root,
                "lib/main.dart",
                """
                Future<void> main() async {
                  final raw = File('cfg.json').readAsStringSync();
                  await loadPrefs();
                  await bootDaemon();
                  runApp(const MyApp());
                }
                """,
            )
            self._write(
                root,
                "lib/screens/home.dart",
                """
                class Home extends StatelessWidget {
                  @override
                  Widget build(BuildContext context) {
                    final ok = Directory('/tmp').existsSync();
                    return Text('$ok');
                  }
                }
                """,
            )
            findings = auditor.audit_project(root)
            rules = [f.rule for f in findings]
            self.assertEqual(rules.count("FLPF-LCH-01"), 2)
            self.assertIn("FLPF-LCH-02", rules)

    def test_flags_root_listenable_builder_and_build_allocations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(
                root,
                "lib/main.dart",
                """
                class App extends StatelessWidget {
                  @override
                  Widget build(BuildContext context) {
                    final ctrl = TextEditingController();
                    final re = RegExp(r'\\d+');
                    final parsed = jsonDecode('{}');
                    return ListenableBuilder(
                      listenable: state,
                      builder: (_, __) => MacosApp.router(routerConfig: router),
                    );
                  }
                }
                """,
            )
            findings = auditor.audit_project(root)
            rules = {f.rule for f in findings}
            self.assertIn("FLPF-RBLD-01", rules)
            self.assertIn("FLPF-RBLD-02", rules)
            self.assertIn("FLPF-ISO-01", rules)

    def test_flags_eager_scroll_column_and_hot_loop_raster(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(
                root,
                "lib/widgets/list.dart",
                """
                Widget eager(List<String> items) => SingleChildScrollView(
                  child: Column(
                    children: items.map((e) => Text(e)).toList(),
                  ),
                );

                Widget formWithPopup(List<String> epics) => SingleChildScrollView(
                  child: Column(
                    children: [
                      const Text('Form'),
                      MacosPopupButton<String>(
                        items: epics.map((e) => MacosPopupMenuItem(value: e, child: Text(e))).toList(),
                      ),
                    ],
                  ),
                );

                Widget heavy(List<String> items) => ListView.builder(
                  itemCount: items.length,
                  itemBuilder: (context, index) {
                    return Opacity(
                      opacity: 0.8,
                      child: BackdropFilter(filter: ImageFilter.blur(sigmaX: 4, sigmaY: 4), child: Text(items[index])),
                    );
                  },
                );
                """,
            )
            findings = auditor.audit_project(root)
            list_findings = [f for f in findings if f.rule == "FLPF-LIST-01"]
            self.assertEqual(len(list_findings), 1)
            rules = [f.rule for f in findings]
            self.assertGreaterEqual(rules.count("FLPF-RND-01"), 2)

    def test_flags_fast_timer_and_leaked_controller_in_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(
                root,
                "lib/widgets/panel.dart",
                """
                class _PanelState extends State<Panel> {
                  final TextEditingController _search = TextEditingController();
                  final ScrollController _ok = ScrollController();

                  @override
                  void initState() {
                    super.initState();
                    Timer.periodic(const Duration(milliseconds: 16), (_) => setState(() {}));
                  }

                  @override
                  void dispose() {
                    _ok.dispose();
                    super.dispose();
                  }

                  @override
                  Widget build(BuildContext context) => const SizedBox();
                }
                """,
            )
            findings = auditor.audit_project(root)
            rules = {f.rule for f in findings}
            self.assertIn("FLPF-RND-02", rules)
            leaks = [f for f in findings if f.rule == "FLPF-LEAK-01"]
            self.assertEqual(len(leaks), 1)
            self.assertIn("_search", leaks[0].message)

    def test_clean_project_passes_and_sarif_valid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(
                root,
                "analysis_options.yaml",
                "analyzer:\n  language:\n    strict-casts: true\n    strict-inference: true\n",
            )
            self._write(
                root,
                "lib/main.dart",
                """
                void main() {
                  WidgetsFlutterBinding.ensureInitialized();
                  runApp(const MyApp());
                }
                """,
            )
            self._write(
                root,
                "lib/widgets/good.dart",
                """
                class _GoodState extends State<Good> {
                  final TextEditingController _ctrl = TextEditingController();
                  static final RegExp _re = RegExp(r'\\w+');

                  @override
                  void dispose() {
                    _ctrl.dispose();
                    super.dispose();
                  }

                  @override
                  Widget build(BuildContext context) => ListView.builder(
                    itemCount: 10,
                    itemBuilder: (_, i) => Text('$i'),
                  );
                }
                """,
            )
            findings = auditor.audit_project(root)
            self.assertEqual(findings, [])
            sarif = auditor.to_sarif(findings)
            self.assertEqual(sarif["version"], "2.1.0")
            self.assertEqual(len(json.loads(json.dumps(sarif))["runs"][0]["results"]), 0)

    def test_flags_missing_strict_analysis_options(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, "analysis_options.yaml", "include: package:flutter_lints/flutter.yaml\n")
            findings = auditor.audit_project(root)
            self.assertEqual([f.rule for f in findings], ["FLPF-ARC-01"])


if __name__ == "__main__":
    unittest.main()
