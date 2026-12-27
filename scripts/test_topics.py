"""Run with python3 scripts/test_topics.py from the skill root."""
from collections import Counter
import json
import unittest
import atlas
from topics import classify

class TopicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = atlas.read(atlas.DATA)
        cls.index = {row["id"]: row for row in cls.rows}

    def test_every_case_can_be_filtered(self):
        self.assertEqual(len(self.rows), len(self.index))
        self.assertTrue(all(row["topic"].strip() for row in self.rows))
        self.assertTrue(all(row["group"] for row in self.rows))

    def test_topic_and_synonym_search(self):
        for q in ("残局象棋", "象棋 残局", "棋摊"):
            plan = atlas.make_query(self.rows, q)
            self.assertTrue(atlas.matches(self.index["A6b7e8f0ec1"], plan))
        self.assertEqual(self.index["Ae33629e9d2"]["topic"], "收藏品交易")
        self.assertFalse(atlas.matches(self.index["Ae33629e9d2"], "象棋残局"))
        self.assertEqual(self.index["A41adbf1ff5"]["topic"], "跨境电商代购垫资")
        self.assertEqual(self.index["A0f8c3ce779"]["topic"], "投资平台提现受阻")

    def test_reversed_token_order(self):
        topics = Counter(r["topic"] for r in self.rows)
        for query, expected in [("返利刷单", "兼职刷单返利"), ("借车费", "街头借路费")]:
            plan = atlas.make_query(self.rows, query)
            self.assertIn(expected, topics)
            self.assertTrue(atlas.matches({"topic": expected}, plan))

    def test_multi_keyword_search(self):
        vocab=atlas.vocabulary_for(self.rows)
        for phrase,parts in [('支付免密',['支付','免密']),('微信免密支付',['微信','免密','支付']),('转账微信老人',['转账','微信','老人'])]:
            self.assertEqual(atlas.split_words(phrase,vocab),parts)
            plan=atlas.make_query(self.rows,phrase)
            self.assertTrue(atlas.matches({'title':'和'.join(reversed(parts))},plan))
            self.assertFalse(atlas.matches({'title':'和'.join(parts[:-1])},plan))

    def test_lending_context(self):
        self.assertTrue(all(x["group"]=="街头与民间" for x in self.rows if x["topic"]=="街头借路费"))

    def test_similar_rows_exclude_self(self):
        ref = self.index["A6b7e8f0ec1"]
        matches = list(atlas.similar(self.rows, ref))
        self.assertGreater(len(matches), 2)
        for score, case in matches:
            self.assertTrue(0 < score <= 1.000001)
            self.assertNotEqual(case["id"], ref["id"])
            self.assertEqual(case["topic"], ref["topic"])

    def test_amount_separators(self):
        for amount,expected in [('1,000元','1000元'), ('１，０００元','1000元'), ('1,000,000元','1000000元')]:
            self.assertEqual(atlas.make_query(self.rows,amount),atlas.make_query(self.rows,expected))
        self.assertEqual(len(atlas.make_query(self.rows,'街头，残局')),2)

    def test_manual_topic_survives_rebuild(self):
        row = atlas.enrich(dict(self.index["A6b7e8f0ec1"],topicOverride="示例小类"))
        classify([row])
        self.assertEqual(row["topic"], "示例小类")

    def test_offline_payload_matches_sources(self):
        page = (atlas.ROOT / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("@@TOPIC_ALIASES@@",page)
        data = json.loads(page.split('id="db">',1)[1].split("</script>",1)[0])
        self.assertEqual([dict(r,link=atlas.original(r)) for r in self.rows],data["rows"])
        self.assertEqual(atlas.episodes(self.rows),data["episodes"])

if __name__ == "__main__":
    unittest.main()
