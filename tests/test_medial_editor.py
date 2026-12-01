import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/editor"))
import model as editor
from display import material


class MedialEditorTests(unittest.TestCase):
    def test_recipe_requires_valid_budget_and_source_indices(self):
        case = SimpleNamespace(surface=SimpleNamespace(vertices=np.zeros((3,3))))
        with patch.object(editor,"specimen",return_value=case):
            with self.assertRaises(ValueError):
                editor.recipe("sample",dict(budget=51,marks=[]))
            for action,ids in [("keep",[0]),("smooth",[1,2]),("smooth",[5])]:
                with self.assertRaises(ValueError):
                    editor.recipe("sample",dict(budget=75,marks=[dict(action=action,vertices=ids,depth=10)]))

    def test_overlapping_smoothing_uses_maximum_loss_and_preserves_original_radii(self):
        model = (np.zeros((3,3)),None,None,None,np.array([2.,2.,2.]))
        case = SimpleNamespace(model=model)
        deltas = [(np.array([.2,1.,0]),1.),(np.array([.5,.8,0]),1.)]
        marks = (("smooth",(0,),50),("smooth",(1,),100))
        with patch.object(editor,"specimen",return_value=case),patch.object(editor,"radius_delta",side_effect=deltas):
            amended,_ = editor.adjusted("sample",marks)
        np.testing.assert_allclose(amended[-1],[1.5,1.2,2])
        np.testing.assert_allclose(model[-1],[2,2,2])

    def test_protection_takes_precedence_over_smoothing(self):
        points = np.array([[0.,0,0],[0,1,0],[1,0,0],[2,2,2]])
        model = (points,np.array([[0,1,2]]),np.empty((0,2),int),np.array([3]),np.ones(4))
        marks = (("keep",(0,1),100),("smooth",(0,),100))
        with patch.object(editor,"specimen",return_value=SimpleNamespace(model=model)),patch.object(editor,"owners",return_value={0}):
            with patch.object(editor,"radius_delta",return_value=(np.ones(4)*.5,1.)):
                amended,anchors = editor.adjusted("sample",marks)
        self.assertEqual(anchors,{0})
        np.testing.assert_allclose(amended[-1],[1,1,1,.5])

    def test_cut_ignores_distant_spheres_and_changes_with_actual_radius(self):
        x,y = np.meshgrid(np.linspace(-2,2,145),np.linspace(-1,1,65))
        points = np.column_stack((x.ravel(),y.ravel(),np.zeros(x.size)))
        model = (np.array([[0.,0,0],[10.,0,0]]),np.empty((0,3),int),np.empty((0,2),int),np.arange(2),np.array([.8,1.]))
        big = np.asarray(material(model,points)[0])
        small = np.asarray(material((*model[:-1],np.array([.4,1.])),points)[0])
        self.assertGreater(np.ptp(big[:,0]),1.8*np.ptp(small[:,0]))
