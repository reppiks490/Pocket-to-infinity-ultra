import unittest
from universe_rest import execute
from pocket_executor import ProviderError
PROJECT={"id":42,"name":"GitLab","path_with_namespace":"gitlab-org/gitlab","visibility":"public"}
BRANCH={"name":"master","commit":{"id":"a"*40,"title":"Example change"}}
class Metadata(unittest.TestCase):
 def test_project_normal_path_and_id(self):
  for a in ({"id":"gitlab-org/gitlab"},{"id":"42"}):self.assertEqual(execute("gitlab.project",a,lambda *_:PROJECT)["records"],PROJECT)
 def test_project_wrong_identity(self):
  rows=[{"name":"GitLab","path_with_namespace":"gitlab-org/gitlab"},{**PROJECT,"path_with_namespace":"other/project"},{**PROJECT,"name":" "},{**PROJECT,"id":"42"}]
  for row in rows:
   with self.subTest(row=row),self.assertRaises(ProviderError):execute("gitlab.project",{"id":"gitlab-org/gitlab"},lambda *_:row)
  with self.assertRaises(ProviderError):execute("gitlab.project",{"id":"43"},lambda *_:PROJECT)
 def test_branch_positive_and_incomplete(self):
  self.assertEqual(execute("gitlab.branch",{"id":"gitlab-org/gitlab","branch":"master"},lambda *_:BRANCH)["records"],{"name":"master","commit.id":"a"*40,"commit.title":"Example change"})
  for row in ({"name":"master"},{"name":"other","commit":BRANCH["commit"]},{"name":"master","commit":{"id":"abc"}}):
   with self.subTest(row=row),self.assertRaises(ProviderError):execute("gitlab.branch",{"id":"gitlab-org/gitlab","branch":"master"},lambda *_:row)
if __name__=="__main__":unittest.main()
