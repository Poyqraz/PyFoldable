"""Centrifugal force and moment resultant of rigid bodies spinning about the rotor z axis (the R13 root-load correction).

The archived R13 root row put the outer blade's mass at the hinge radius; the resultant sums each body at its own centre of
mass, with its moment about a chosen root point and the body's own products of inertia.
"""
import math

import numpy as np
import pytest

from pyfoldable.prototype import mass
from pyfoldable.prototype.mass import MassProps

OMEGA = 6000.0 * 2.0 * math.pi / 60.0
Q = np.array([-3.0, 7.0, 4.0])                      # a root point off the rotor axis (synthetic, eccentric like a shank)


def point(m_g, c_mm):
    return MassProps(m_g, tuple(map(float, c_mm)), ((0.0,) * 3,) * 3, 0.0, "point")


def test_moving_one_body_radially_at_constant_mass_changes_force_and_moment_as_m_omega2_dr():
    inner, cg = point(10.0, (0.6, 60.0, 4.0)), np.array([1.8, 90.0, 2.0])
    u = np.array([cg[0], cg[1], 0.0]) / math.hypot(cg[0], cg[1])
    dr = 12.0
    a = mass.centrifugal_resultant([inner, point(3.13, cg)], OMEGA, Q)
    b = mass.centrifugal_resultant([inner, point(3.13, cg + dr * u)], OMEGA, Q)
    dF = np.array(b["force_n"]) - np.array(a["force_n"])
    assert dF == pytest.approx(3.13e-3 * OMEGA ** 2 * dr * 1e-3 * u, rel=1e-12, abs=1e-12)
    # the moment change about Q: the new force about its new arm, less the old
    f1, f2 = 3.13e-3 * OMEGA ** 2 * 1e-3 * np.array([cg[0], cg[1], 0.0]), 3.13e-3 * OMEGA ** 2 * 1e-3 * np.array([(cg + dr * u)[0], (cg + dr * u)[1], 0.0])
    dM = np.cross(cg + dr * u - Q, f2) - np.cross(cg - Q, f1)
    assert np.array(b["moment_nmm"]) - np.array(a["moment_nmm"]) == pytest.approx(dM, rel=1e-12, abs=1e-9)


def test_the_hinge_radius_substitution_underestimates_the_pull_out():
    inner, outer_cg, hinge = point(10.0, (0.6, 60.0, 4.0)), (1.8, 104.0, 2.0), (3.0, 90.0, 2.5)
    real = mass.centrifugal_resultant([inner, point(3.13, outer_cg)], OMEGA, Q)
    substituted = mass.centrifugal_resultant([inner, point(3.13, hinge)], OMEGA, Q)
    assert substituted["force_n"][1] < real["force_n"][1]
    assert real["force_n"][1] - substituted["force_n"][1] == pytest.approx(3.13e-3 * OMEGA ** 2 * (104.0 - 90.0) * 1e-3, rel=1e-12)


def test_a_body_carries_its_own_products_of_inertia_into_the_moment():
    # a dumbbell as one rigid body gives the resultant of its two point masses: the point-mass form alone (CG only) does not
    p1, p2 = point(2.0, (3.0, 40.0, 1.0)), point(2.0, (-3.0, 44.0, 6.0))
    one = mass.combine([p1, p2])
    two = mass.centrifugal_resultant([p1, p2], OMEGA, Q)
    body = mass.centrifugal_resultant([one], OMEGA, Q)
    assert body["force_n"] == pytest.approx(two["force_n"], rel=1e-12)
    assert body["moment_nmm"] == pytest.approx(two["moment_nmm"], rel=1e-10)
    assert np.abs(np.array(body["moment_inertia_nmm"])).max() > 1.0      # the products' term is not negligible here
    assert np.array(body["moment_point_mass_nmm"]) + np.array(body["moment_inertia_nmm"]) == pytest.approx(body["moment_nmm"], rel=1e-12)
