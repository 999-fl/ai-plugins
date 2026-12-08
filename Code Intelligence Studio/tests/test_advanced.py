import tempfile
import unittest
from pathlib import Path
from code_intelligence_mcp import advanced

class AdvancedToolSmokeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'src').mkdir()
        (self.root / 'tests').mkdir()
        (self.root / 'src' / 'app.py').write_text('def hello():\n    return "ok"\n\n# TODO fix this\n', encoding='utf-8')
        (self.root / 'tests' / 'test_app.py').write_text('def test_hello():\n    assert True\n', encoding='utf-8')
        (self.root / 'package.json').write_text('{"scripts":{"test":"pytest"},"dependencies":{"x":"*"}}', encoding='utf-8')
        (self.root / 'README.md').write_text('[missing](./missing.md)\n', encoding='utf-8')
    def tearDown(self): self.tmp.cleanup()
    def test_tree_and_test_inventory(self):
        self.assertGreaterEqual(advanced.inspect_tree(str(self.root))['count'], 4)
        self.assertEqual(advanced.inspect_test_inventory(str(self.root))['count'], 1)
    def test_todo_and_local_links(self):
        self.assertEqual(advanced.inspect_todo_debt(str(self.root))['count'], 1)
        self.assertEqual(advanced.inspect_docs_links(str(self.root))['count'], 1)
    def test_package_and_dependency_hygiene(self):
        self.assertEqual(advanced.inspect_package_scripts(str(self.root))['count'], 1)
        self.assertTrue(advanced.inspect_dependency_risk(str(self.root))['manifests'][0]['potential_risks'])
    def test_read_only_tool_count(self):
        self.assertEqual(len(advanced.list_tools()), 17)

if __name__ == '__main__': unittest.main()
