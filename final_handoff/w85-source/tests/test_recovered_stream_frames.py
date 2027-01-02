import unittest,random
import pocket
class RecoveredStreamFrames(unittest.TestCase):
    def oracle(self,raw):
        lines=raw.split(b'\n');result=[]
        for i,line in enumerate(lines):
            if i<len(lines)-1 and line.endswith(b'\r'):line=line[:-1]
            if b'\r' in line:raise ValueError()
            if line.strip(b' \t'):result.append(line)
        return result
    def test_random_split_oracle(self):
        fn=getattr(pocket,'bridge_physical_frames',None);self.assertIsNotNone(fn)
        rng=random.Random(76);cases=[b'',b'1\n',b'1\r\n2',b'1\r2',b'\r\n\n',b'1\r']
        cases += [bytes(rng.choice(b'abc \t\r\n') for _ in range(rng.randrange(100))) for _ in range(1000)]
        for raw in cases:
            try:expected=self.oracle(raw)
            except ValueError:
                with self.assertRaises(pocket.Refusal):list(fn(raw))
            else:self.assertEqual(list(fn(raw)),expected)
    def test_lazy_later_invalid(self):
        fn=getattr(pocket,'bridge_physical_frames',None);self.assertIsNotNone(fn)
        it=fn(b'a\nb\rc')
        self.assertEqual(next(it),b'a')
        with self.assertRaises(pocket.Refusal):next(it)
