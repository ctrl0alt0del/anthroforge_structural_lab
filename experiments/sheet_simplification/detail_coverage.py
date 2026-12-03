"""Measure one-sided area loss and gain relative to the 5% baseline in three fixed views."""
from enclosing_run import angle_footprints


class FootprintBudget:
    def __init__(self, reference, axes, fraction):
        self.reference = reference
        self.axes = axes
        self.fraction = fraction

    def __call__(self, vertices, faces):
        trial = angle_footprints((vertices, faces), self.axes)
        for base, shape in zip(self.reference, trial):
            limit = self.fraction * base.area
            if base.difference(shape).area > limit or shape.difference(base).area > limit:
                return False
        return True
