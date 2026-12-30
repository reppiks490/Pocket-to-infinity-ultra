import unittest
from pocket_executor import Executor
class DevTests(unittest.TestCase):
    def call(self, route, args, expected):
        exe=Executor(lambda *x: self.fail("unexpected network"))
        a=exe.run(route,args,"plan")
        self.assertEqual(a["status"],"READY_TO_TEST",a)
        r=exe.run(route,args,"execute")
        self.assertEqual(r["status"],"EXECUTED",r)
        self.assertEqual(r["result"],expected)
    def test_semver_normative(self):
        versions="1.0.0-alpha 1.0.0-alpha.1 1.0.0-alpha.beta 1.0.0-beta 1.0.0-beta.2 1.0.0-beta.11 1.0.0-rc.1 1.0.0".split()
        for a,b in zip(versions,versions[1:]): self.call("dev.semver_compare",{"left":a,"right":b},{"order":-1})
        self.call("dev.semver_compare",{"left":"1.2.3+a","right":"1.2.3+b"},{"order":0})
    def test_select(self):
        self.call("dev.semver_select",{"versions":["1.1.0","1.3.0-beta","1.2.0","2.0.0"],"constraints":[">=1.0.0","<2.0.0"],"include_prerelease":False},{"selected":"1.2.0","matching":["1.2.0","1.1.0"]})
    def test_dependency(self):
        self.call("dev.dependency_audit",{"installed":[["app","1.0.0"],["dep","2.0.0"]],"requirements":[["app","dep",">=1.0.0"],["app","dep","<2.0.0"],["app","missing","=1.0.0"]]}, {"checked":3,"satisfied":1,"findings":[{"from":"app","dependency":"dep","constraint":"<2.0.0","status":"VERSION_CONFLICT","installed":"2.0.0"},{"from":"app","dependency":"missing","constraint":"=1.0.0","status":"MISSING","installed":None}]})
    def test_license(self):
        self.call("dev.license_policy",{"expression":"(MIT OR GPL-3.0-only) AND Apache-2.0","allowed":["MIT","Apache-2.0"],"denied":["GPL-3.0-only"]},{"decision":"ALLOW","identifiers":["Apache-2.0","GPL-3.0-only","MIT"],"unknown":[]})
        self.call("dev.license_policy",{"expression":"MIT AND LicenseRef-private","allowed":["MIT"],"denied":[]},{"decision":"REVIEW","identifiers":["LicenseRef-private","MIT"],"unknown":["LicenseRef-private"]})
    def test_lock_diff(self):
        self.call("dev.lock_diff",{"before":[["a","1.0.0","sha512-old"],["b","1.0.0","sha512-b"]],"after":[["a","1.0.0","sha512-new"],["c","2.0.0","sha512-c"]]}, {"added":["c"],"removed":["b"],"version_changed":[],"integrity_changed":["a"],"same_version_integrity_changed":["a"],"unchanged":[]})
    def test_manifest(self):
        self.call("dev.manifest_verify",{"expected":[["a.txt","0"*64],["b.txt","1"*64]],"observed":[["a.txt","0"*64],["c.txt","2"*64]]},{"valid":False,"matched":["a.txt"],"missing":["b.txt"],"unexpected":["c.txt"],"mismatched":[]})
    def test_invalid(self):
        exe=Executor()
        for route,args in [
            ("dev.semver_compare",{"left":"1.01.0","right":"1.0.0"}),
            ("dev.semver_select",{"versions":["1.0.0"],"constraints":["^1.0"],"include_prerelease":False}),
            ("dev.dependency_audit",{"installed":[["a","1.0.0"],["a","1.0.1"]],"requirements":[]}),
            ("dev.license_policy",{"expression":"MIT OR","allowed":["MIT"],"denied":[]}),
            ("dev.lock_diff",{"before":[["a","1.0.0","sha512-x"],["a","1.0.0","sha512-x"]],"after":[]}),
            ("dev.manifest_verify",{"expected":[["../escape","0"*64]],"observed":[]})]:
            self.assertEqual(exe.run(route,args,"execute")["status"],"REFUSED",(route,args))
if __name__=="__main__":unittest.main()
