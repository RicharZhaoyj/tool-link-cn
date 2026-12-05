"""Offline checks for matched price comparisons and published HeyGen copy."""
import ast
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from build_static import build_tool_card
from build_tool_pages import build_html
from pricing import verified_discount


class PriceComparisons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "tools.json").read_text())
        cls.home = (ROOT / "index.html").read_text()
        cls.heygen = next(x for x in cls.data if x["id"] == "CUR-023")
        cls.pair = {"plan": "Creator", "billingBasis": "monthly",
                    "eligibility": "all", "sourceUrl": "https://example.com/pricing",
                    "currentPrice": "$20", "referencePrice": "$40"}
        cls.example = {**cls.heygen, "price": "$20", "originalPrice": "$40",
                       "priceSuffix": "/月", "title": "Fixture",
                       "priceComparison": cls.pair}

    def cases(self):
        def pair(**kwargs):
            return {**self.example, "priceComparison": {**self.pair, **kwargs}}

        return [
            (self.example, 50),
            ({**self.example, "priceComparison": None}, None),
            (pair(plan=""), None),
            (pair(eligibility=""), None),
            (pair(billingBasis=""), None),
            (pair(sourceUrl="http://example.com"), None),
            (pair(sourceUrl="https:///pricing"), None),
            ({**self.example, "price": "$25"}, None),
            ({**pair(currentPrice="$0"), "price": "$0"}, None),
            ({**pair(currentPrice="€20"), "price": "€20"}, None),
            ({**pair(currentPrice="$40"), "price": "$40"}, None),
            (self.heygen, None),
        ]

    def test_python_renderers_and_gate(self):
        for tool, expected in self.cases():
            with self.subTest(tool=tool):
                self.assertEqual(verified_discount(tool), expected)
                for html in (build_tool_card(tool, {}), build_html(tool, self.data, {})):
                    self.assertEqual("line-through" in html, expected is not None)
                    self.assertEqual('class="discount-tag' in html, expected is not None)
                    if expected is not None:
                        self.assertIn(f"-{expected}%", html)

    @unittest.skipUnless(shutil.which("node"), "Node.js unavailable")
    def test_browser_filter_and_search_rendering(self):
        source = re.search(r"<script>\s*((?:(?!</script>).)*function renderTools\(\).*?)</script>",
                           self.home, re.S).group(1)
        tests = r"""
const assert = require('node:assert/strict');
const grid = {innerHTML: ''}, empty = {classList: {add() {}, remove() {}}};
const listeners = {};
const search = {addEventListener: (type, fn) => { listeners[type] = fn; }};
const document = {
    getElementById: key => ({'tool-grid': grid, 'empty-state': empty, 'search-input': search})[key],
    addEventListener: (type, fn) => { listeners[type] = fn; },
    querySelectorAll: () => []
};
const window = {};
""" + source + r"""
for (const [tool, expected] of CASES) {
    allTools = [tool, {...tool, title: 'Another category', tag: 'unrelated'}];
    listeners.click({target: {classList: {contains: () => true, add() {}},
                              dataset: {filter: tool.tag}}});
    listeners.input({target: {value: tool.title}});

    assert(grid.innerHTML.includes(tool.title));
    assert(!grid.innerHTML.includes('Another category'));
    assert.equal(getDiscountPercent(tool), expected);
    assert.equal(grid.innerHTML.includes('line-through'), expected !== null);
    assert.equal(grid.innerHTML.includes('discount-tag'), expected !== null);
}
"""
        result = subprocess.run(["node", "-"], input=tests.replace("CASES", json.dumps(self.cases())),
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_noscript_generated_comparison_and_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            for file in ("index.html", "pricing.py", "build_noscript.py"):
                shutil.copyfile(ROOT / file, dest / file)
            (dest / "tools.json").write_text(json.dumps([self.heygen,
                {**self.example, "id": "CUR-FIXTURE"}]))
            subprocess.run([sys.executable, dest / "build_noscript.py"], check=True,
                           capture_output=True, text=True)
            html = (dest / "index.html").read_text().split("<!-- SEO_NOSCRIPT_START -->")[1]
            self.assertEqual(html.count("text-decoration:line-through"), 1)
            self.assertEqual(html.count("-50%"), 1)
            self.assertIn("https://www.heygen.com/pricing", html)

    def test_sync_and_public_html(self):
        tree = ast.parse((ROOT / "update.py").read_text())
        fn = next(x for x in tree.body if isinstance(x, ast.FunctionDef)
                  and x.name == "get_manual_curated_deals")
        seed = ast.literal_eval(next(x.value for x in fn.body if isinstance(x, ast.Return)))
        self.assertEqual(self.heygen, next(x for x in seed if x["id"] == "CUR-023"))
        self.assertEqual(self.heygen["originalPrice"], "")
        self.assertEqual(self.home.count("https://www.heygen.com/pricing"), 3)
        self.assertIn("$29/月", self.home)
        static = re.sub(r"<script\b.*?</script>", "", self.home, flags=re.S)
        paths = [*ROOT.glob("tools/*.html"), *ROOT.glob("category/*.html")]
        for html in [static, *(p.read_text() for p in paths)]:
            self.assertNotRegex(html, r'<span [^>]*(?:line-through|class="discount-tag)')
        for page in ("tools/cur-023-heygen.html", "category/video.html"):
            html = (ROOT / page).read_text()
            for value in ("$29/月", "$288", "订阅"):
                self.assertIn(value, html)
