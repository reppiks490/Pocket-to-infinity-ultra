"""Small geographic and planar property checks with fixed fixtures."""
import math
import random
import unittest
import lab_mapping as m
from lab_core import Refused


class MappingTests(unittest.TestCase):
    def test_utm(self):
        # Independent Eiffel Tower fixture published by Chris Veness, geodesy/utm.js.
        paris=m.utm([2.2945,48.8582])
        self.assertAlmostEqual(paris['easting'],448251.795,delta=.002)
        self.assertAlmostEqual(paris['northing'],5411932.678,delta=.002)
        rng=random.Random(12)
        points=[[-180,-80],[180,84],[9,73],[21,75],[3,60],[2.2945,48.8582]]
        points.extend([[rng.uniform(-179,179),rng.uniform(-80,84)] for _ in range(2500)])
        for p in points:
            r=m.utm(p)
            q=m.from_utm(r["zone"],r["hemisphere"],r["easting"],r["northing"])["point"]
            self.assertLess(m._dist(p,q),.001)
        self.assertEqual(m.utm([4,61])["epsg"],32632)
        self.assertEqual(m.utm([11,79])["zone"],33)

    def test_planar(self):
        r=random.Random(899)
        for _ in range(45):
            sites=[[r.uniform(-9,9),r.uniform(-9,9)] for j in range(10)]
            result=m.voronoi(sites,[-10,-10,10,10])
            self.assertAlmostEqual(result["total"],400)
            for center,cell in zip(sites,result["cells"]):
                for p in cell:
                    self.assertLessEqual(math.dist(center,p),min(math.dist(c,p) for c in sites)+1e-9)
        for poly in ([[0,0],[5,0],[5,1],[1,1],[1,5],[0,5]],[[1,2],[3,4],[5,0]]):
            r=m.triangulate(poly)
            self.assertAlmostEqual(r["area"],m.triangulate(poly[::-1])["area"])
            self.assertEqual(r["face_count"],len(poly)-2)
        with self.assertRaises(Refused):
            m.triangulate([[1,1],[4,4],[4,0],[0,4]])

    def test_edges(self):
        ring=[[0,0],[5,0],[5,1],[1,1],[1,5],[0,5]]
        point=m.label(ring,.005)
        self.assertTrue(point["precision_met"])
        self.assertAlmostEqual(point["clearance"],2-math.sqrt(2),delta=.005)
        self.assertTrue(m.radius_box([0,89.95],30000)["polar"])
        self.assertAlmostEqual(m.sphere_area([[[179,0],[-179,0],[-179,1],[179,1]]])["area_m2"],
                               m.sphere_area([[[0,0],[2,0],[2,1],[0,1]]])["area_m2"])
        self.assertEqual(m.clip_path([[-4,0],[-1,0],[0,0]],[0,0,2,2])["runs"],0)
        self.assertEqual(m.clip_path([[1,0],[1,0],[2,0]],[0,0,2,2])["runs"],1)
        self.assertEqual(m.spatial_join([[0,0],[4,4]], [ring])["regions_by_point"],[[0],[]])
        partial=m.slice_route([[179.99,0],[-179.99,0]],100,2000)["track"]
        self.assertGreater(partial[0][0],179)
        self.assertLess(partial[1][0],-179)

    def test_spatial_queries(self):
        rng=random.Random(1983)
        boxes=[]
        for _ in range(100):
            x,y=rng.uniform(0,10),rng.uniform(0,10)
            boxes.append([x,y,x+1,y+1])
        match=m.window_queries(boxes,boxes)["matches"]
        for k,(x,y,r,s) in enumerate(boxes):
            self.assertEqual(match[k],[i for i,(a,b,c,d) in enumerate(boxes)
                                       if max(x,a)<=min(r,c) and max(y,b)<=min(s,d)])

