"""Offline parser and coverage checks. Run python -m unittest test_surplus_gold."""
from datetime import date
import json
import unittest
import surplus_gold as gold


class TestGold(unittest.TestCase):
    def test_annual_coverage(self):
        rows = [
            dict(flowCode=flow, cmdCode=code, reporterCode=156, period="2021",
                 freqCode="A", typeCode="C", partnerCode=0, partner2Code=0,
                 motCode=0, customsCode="C00", classificationSearchCode="HS",
                 primaryValue=value)
            for flow in ("X", "M", "RM")
            for code, value in [("7108",108), ("710812",100), ("710813",5), ("710811",3)]
        ]
        def parse():
            return gold._annual(json.dumps(dict(data=rows,count=len(rows))),2021)
        self.assertEqual(parse(), {"imports":105,"exports":105})
        rows[0]["reporterCode"] = 124
        with self.assertRaisesRegex(ValueError,"unmatched"):
            parse()
        rows[0]["reporterCode"] = 156
        del rows[1]
        with self.assertRaisesRegex(ValueError,"incomplete"):
            parse()

    def test_reject_partial_month(self):
        row = {"imports":1,"exports":2}
        with self.assertRaisesRegex(ValueError,"matching"):
            gold._monthly({"2022-01":row},{"2022-02":row})
        with self.assertRaisesRegex(ValueError,"matching"):
            gold._monthly({"2022-01":row},{"2022-01":{"imports":9}})
        self.assertEqual(gold._monthly({"2022-01":row},{"2022-01":row}),
                         {"2022-01":{"imports":2,"exports":4}})

    def test_scaling_and_aggregate(self):
        def section(flow, unit):
            months = " ".join(f"2022年{i}月 1.25{unit} -" for i in range(1,13))
            return f"{flow}总额 15{unit} 美元 {flow} 月份 金额(万美元) 环比 {months} TOP 10"
        page = "7108120000 非货币用 " + section("进口","亿") + " " + section("出口","万")
        self.assertEqual(gold._hs(page,"710812")["2022-12"],
                         {"imports":125_000_000, "exports":12_500})
        with self.assertRaisesRegex(ValueError,"rounded"):
            gold._hs(page.replace("15亿","50亿"),"710812")

    def test_roll_forward(self):
        before = {"unit":"USD","codes":list(gold.CODES), "via":{"2022-11":"HS"},
                  "annual":{str(date.today().year-1):{"imports":10,"exports":1}},
                  "monthly":{"2022-11":{"imports":10,"exports":1}}}
        def read(url):
            if "gtradedata" not in url:
                raise OSError("unavailable")
            product = url.rsplit("/",1)[1].split(".")[0]
            return (f"HS Code {product} 非货币 中国进口 · 2022年12月 进口金额 1,001 美元 "
                    "中国出口 · 2022年12月 出口金额 201 美元")
        result = gold.fetch(before,read=read)
        self.assertEqual(result["monthly"]["2022-12"], {"imports":2002,"exports":402})
        self.assertEqual(result["monthly"]["2022-11"],before["monthly"]["2022-11"])
        self.assertEqual(len(before["monthly"]),1)
        self.assertEqual(result["via"]["2022-12"],"GT")
        self.assertTrue(result["warnings"])


if __name__ == "__main__":
    unittest.main()
