"""Offline checks for SAFE's workbook, preliminary release and replacement policy."""
import io
import unittest
import zipfile
from unittest.mock import patch

import surplus_bop as bop

# Item and USD 100 million columns of SAFE's 13 Nov 2026 Q3 release.
Q3 = [('1. Current account',2761), ('1.A.a Goods',3501), ('Credit',12133), ('Debit',-8632),
      ('1.A.b Services',-639), ('Credit',1158), ('Debit',-1797),
      ('1.A.b.3 Transport',-180), ('1.A.b.4 Travel',-468), ('Credit',146), ('Debit',-613),
      ('1.B Primary Income',-168), ('1.C Secondary Income',67)]


def preliminary():
    rows = [('Item','USD 100 &nbsp;million')]+Q3
    cells = ''.join(f'<tr><td>{key}</td><td>RMB</td><td>{v}</td></tr>' for key,v in rows)
    return ("China's Balance of Payments, Q3 2026 (Preliminary Data)"
            f"<table>{cells}</table><table>first three quarters</table>")


def workbook():
    f = io.BytesIO()
    with zipfile.ZipFile(f, 'w') as z:
        z.writestr('xl/workbook.xml','<workbook xmlns:r="u"><sheets><sheet name="quarterly(USD)" r:id="rId4"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels','<Relationships><Relationship Id="rId4" Target="worksheets/test.xml"/></Relationships>')
        z.writestr('xl/sharedStrings.xml','<sst><si><t>Unit: in 100 million of US dollars</t></si></sst>')
        # Revised workbook is more precise than the rounded preliminary release.
        rows = [('Item','2026Q3')]+[(k,145 if v==146 else v) for k,v in Q3]
        body = ''.join(f'<row><c r="C{i}"><v>{k}</v></c><c r="G{i}"><v>{v}</v></c></row>'
                       for i,(k,v) in enumerate(rows,2))
        z.writestr('xl/worksheets/test.xml','<worksheet><sheetData><row><c r="B1" t="s"><v>0</v></c></row>'+body+'</sheetData></worksheet>')
    return f.getvalue()


class TestSurplusBop(unittest.TestCase):
    def test_first_table_in_usd_billions(self):
        key,r = bop.parse_preliminary(preliminary())
        self.assertEqual(key,'2026-Q3')
        self.assertTrue(r['preliminary'])
        self.assertEqual((r['exports'],r['imports'],r['goods']),(1213.3,863.2,350.1))
        self.assertEqual((r['services'], r['primary'], r['secondary'], r['current']),(-63.9,-16.8,6.7,276.1))
        self.assertEqual(r['travel'],-46.8)  # Preserve published subtotal, even when detail rounds differently.

    def test_reject_unit_period_and_sign_change(self):
        for old,new in [('USD','SDR'), ('Q3','Q1–Q3'), ('-8632','8632'), ('2761','2768')]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                bop.parse_preliminary(preliminary().replace(old,new))

    def test_read_exact_workbook_subtotals(self):
        r = bop.history(workbook())['2026-Q3']
        self.assertFalse(r['preliminary'])
        self.assertEqual(r['travel_receipts'],14.5)
        self.assertEqual(r['imports'],863.2)
        self.assertEqual(bop.next_period('2026-Q4'),'2027-Q1')

    def test_missing_or_older_data_never_overwrites_newer(self):
        _,q = bop.parse_preliminary(preliminary())
        r = bop.history(workbook())['2026-Q3']
        rows = {f'{y}-Q{n}':r for y in range(2014,2027) for n in range(1,5) if (y,n)<=(2026,3)}
        final = {'release':'2026-12-30','rows':rows}
        first = {'release':'2026-09-29','rows':dict(rows,**{'2026-Q3':q})}
        bop.validate_snapshot(final, first)
        with self.assertRaises(ValueError):
            bop.validate_snapshot(first, final)
        with self.assertRaises(ValueError):
            bop.validate_snapshot({'rows':{k:v for k,v in rows.items() if k!='2025-Q1'}})

    def test_release_rolls_into_revised_workbook(self):
        r = bop.history(workbook())['2026-Q3']
        rows = {f'{y}-Q{n}':r for y in range(2014,2027) for n in range(1,5) if (y,n)<=(2026,2)}
        url = '/en/2026/1113/2466.html'
        book = '/en/file/file/20260929/2aa2.xlsx'
        meta = '<meta name="PubDate" content="2026-09-29">'
        doc = {bop.SOURCE:meta+f'<a href="{book}">Workbook</a>',bop.BASE+book:'book',
               bop.INDEX:f'<a href="{url}">SAFE Releases Preliminary Data of the Balance of Payments</a>',
               bop.BASE+url:'<meta name="PubDate" content="2026-11-13">'+preliminary()}
        with patch.object(bop,'history',side_effect=lambda _:dict(rows)):
            a = bop.fetch(lambda url:doc[url].encode())
            self.assertTrue(a['rows']['2026-Q3']['preliminary'])
            rows['2026-Q3']=r
            doc[bop.SOURCE]=doc[bop.SOURCE].replace('2026-09-29','2026-12-30')
            b = bop.fetch(lambda url:doc[url].encode())
            self.assertFalse(b['rows']['2026-Q3']['preliminary'])
            self.assertNotIn('preliminary_source', b)
