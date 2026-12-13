"""Prevent unverified buyout/discount claims for Gamma and Beautiful.ai."""
import ast
import json
import re
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build_static
import build_tool_pages


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class PresentationPricing(unittest.TestCase):
    paths = ("cur-111-gamma.html", "cur-112-beautiful-ai.html")

    def setUp(self):
        self.tools = [t for t in json.loads(read("tools.json")) if t["id"] != "SYNC-INFO"]
        self.items = [next(t for t in self.tools if t["id"] == key)
                      for key in ("CUR-111", "CUR-112")]

    def test_curated_source_matches_published(self):
        tree = ast.parse(read("update.py"))
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "get_manual_curated_deals")
        records = ast.literal_eval(next(n.value for n in fn.body if isinstance(n, ast.Return)))
        for t in self.items:
            self.assertEqual(t, next(x for x in records if x["id"] == t["id"]))
            self.assertEqual(t["pricingModel"], "订阅")
            self.assertEqual(t["originalPrice"], "")
        self.assertEqual(self.items[0]["priceSuffix"], "（免费版）")
        self.assertEqual(self.items[1]["price"], "")

    def test_category_preserves_links_without_buyout_claims(self):
        html = read("category/design.html")
        for path in self.paths:
            self.assertIn(f'href="../tools/{path}"', html)
        for value in ("免费版＋付费订阅", "订阅方案", "https://gamma.app/pricing", "https://www.beautiful.ai/pricing"):
            self.assertIn(value, html)
        for value in ("一次性买断", "后续无费用", "LTD · 终身", "官方验证LTD", "70%", "$12", "$44", "$15"):
            self.assertNotIn(value, html)
        collection = next(x for x in self.schemas(html) if x.get("@type") == "CollectionPage")
        self.assertEqual(collection["url"], "https://tool.link.cn/category/design.html")
        self.assertIn("订阅", collection["description"])

    @staticmethod
    def schemas(text):
        return [json.loads(s) for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)]

    def test_regenerated_details_and_structured_data(self):
        affiliates = build_tool_pages.load_affiliate_links()
        for t, path in zip(self.items, self.paths):
            actual = read(f"tools/{path}")
            self.assertEqual(build_tool_pages.build_html(t, self.tools, affiliates), actual)
            self.assertIn(f"https://tool.link.cn/tools/{path}", actual)
            self.assertIn("订阅方案", actual)
            self.assertIn(f'href="{t["url"]}"', actual)
            for value in ("一次性买断", "后续无费用", "$12", "$44", "$15", "line-through"):
                self.assertNotIn(value, actual)
            schema = next(x for x in self.schemas(actual) if x.get("@type") == "SoftwareApplication")
            if path == self.paths[0]:
                self.assertIn("免费版支持 PPTX 导出", actual)
                self.assertEqual(float(schema["offers"]["price"]), 0)
            else:
                self.assertNotIn("offers", schema)

    def test_home_cards_and_machine_readable_offer(self):
        home = read("index.html")
        ld = json.loads(build_static.build_item_list_schema(self.items))
        self.assertEqual(ld["itemListElement"][0]["item"]["offers"]["price"], "0")
        self.assertNotIn("offers", ld["itemListElement"][1]["item"])
        for item, label in zip(self.items, ("免费版＋付费订阅", "订阅方案")):
            card = build_static.build_tool_card(item, {})
            self.assertIn(label, card)
            self.assertGreaterEqual(home.count(item["desc"]), 3)
            for value in ("discount-tag", "line-through", "$12", "$44", "$15"):
                self.assertNotIn(value, card)

    def test_directory_and_related_cards(self):
        catalog = read("sitemap.html")
        self.assertIn("Gamma 价格与功能 | 免费版及付费订阅", catalog)
        self.assertIn("Beautiful.ai 价格与功能 | 订阅方案", catalog)
        for path in ("cur-063-canva-pro.html", "cur-110-figma.html", *self.paths):
            for target in (t for t in self.paths if t != path):
                m = re.search(r'<a href="'+re.escape(target)+r'".*?</a>', read(f"tools/{path}"), re.S)
                self.assertIsNotNone(m)
                self.assertNotIn("$12", m.group(0))
                self.assertIn("订阅", m.group(0))


if __name__ == "__main__":
    unittest.main()
