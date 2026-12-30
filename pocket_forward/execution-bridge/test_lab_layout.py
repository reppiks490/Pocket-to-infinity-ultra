import base64
import random
import unittest
import xml.etree.ElementTree as ET
from lab_layout import nest,layout_check,sheet_drawing,cargo,audit_cargo,cargo_svg,select_carton
from lab_core import Refused


class LayoutTests(unittest.TestCase):
    def test_sheets(self):
        rng=random.Random(412)
        for i in range(150):
            w,h=rng.randint(10,80),rng.randint(10,60)
            parts=[[rng.randint(1,w+1),rng.randint(1,h+1)] for j in range(20)]
            gap=i%4
            layout=nest([w,h],parts,gap,rotate=i%2==0,max_sheets=4)
            self.assertLessEqual(layout["pages"],4)
            self.assertLessEqual(layout["utilization"],1)
            rows=layout["placements"]
            audit=layout_check([w,h],parts,rows,gap,rotate=i%2==0)
            self.assertEqual(audit["errors"],[])
            self.assertEqual(audit["missing"],layout["unplaced"])
            for j,row in enumerate(rows):
                a,k,x,y,u,v=row
                self.assertLessEqual(x+u,w)
                self.assertLessEqual(y+v,h)
                for b,l,r,s,c,d in rows[:j]:
                    if k==l:
                        self.assertTrue(max(r-x-u,x-r-c,s-y-v,y-s-d)>=gap)
            if rows and i<5:
                svg=base64.b64decode(sheet_drawing([w,h],rows)['file']['base64'])
                ET.fromstring(svg)

    def test_packing(self):
        rng=random.Random(91)
        for i in range(60):
            boxes=[[rng.randint(1,5) for _ in range(3)] for _ in range(10)]
            carton=[10,8,8]
            result=cargo(carton,boxes,rotate=i%2==0)
            plan=result["placements"]
            checked=audit_cargo(carton,boxes,plan,[1]*10,rotate=i%2==0)
            self.assertFalse(checked["errors"])
            self.assertEqual(checked["missing"],result["unplaced"])
            cells=set()
            for _,x,y,z,w,d,h in sorted(plan,key=lambda r:r[3]):
                for u in range(x,x+w):
                    for v in range(y,y+d):
                        if z:
                            self.assertIn((u,v,z-1),cells)
                        for t in range(z,z+h):
                            self.assertNotIn((u,v,t),cells)
                            cells.add((u,v,t))
            self.assertEqual(len(cells),result["volume_used"])
            ET.fromstring(base64.b64decode(cargo_svg(carton,plan)['file']['base64']))

    def test_rejections(self):
        with self.assertRaises(Refused):
            nest([20,10],[[10,-1]])
        with self.assertRaises(Refused):
            cargo([4,3,2],[[1,2]])
        self.assertFalse(layout_check([10,10],[[5,5],[5,5]],[[0,0,0,0,5,5],[1,0,4,4,5,5]])["valid"])
        self.assertFalse(audit_cargo([2,2,2],[[1,1,1]],[[0,0,0,1,1,1,1]],[1])["valid"])
        self.assertIsNone(select_carton([[1,1,1,10]],[[2,1,1]])["selected"])

