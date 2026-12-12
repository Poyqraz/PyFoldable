"""Load-transfer accounting of the contact model's coupling, on cases small enough to calculate by hand (no solver).

The situation the last group guards: a force-distributing coupling that keeps the lever arms of the undeformed model
(a linear RBE3) on a coupled patch that has rotated. The nodal forces then carry a couple the load does not have, and
the balance of applied against reacted loads has to refuse the run; with the arms of the displaced patch it closes.
"""
import numpy as np
import pytest

from pyfoldable.prototype import rotor_fe as rf

EQ = rf.EQUILIBRIUM_TOLERANCE


def rotation(vector):
    """Finite rotation matrix of a rotation vector (Rodrigues)."""
    t = np.linalg.norm(vector)
    k = np.asarray(vector, dtype=float) / t
    K = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]])
    return np.eye(3) + np.sin(t) * K + (1.0 - np.cos(t)) * K @ K


def grid(second_moments, n=(5, 4, 3)):
    """Sixty nodes on a regular grid about the origin with the given sums of x^2, y^2 and z^2."""
    g = np.stack(np.meshgrid(*[np.linspace(-1.0, 1.0, k) for k in n], indexing="ij"), axis=-1).reshape(-1, 3)
    return g * np.sqrt(np.asarray(second_moments) / (g ** 2).sum(axis=0))


# ---------------------------------------------------------------- transfer of a force, a moment, a frame, a point
def test_a_force_transfers_with_its_lever_arm_and_a_moment_unchanged():
    assert rf.wrench([0.0, 10.0, 0.0], at=[3.0, 0.0, 0.0]).tolist() == [0.0, 10.0, 0.0, 0.0, 0.0, 30.0]          # 3 mm x 10 N about +z
    assert rf.wrench([0.0, 10.0, 0.0], at=[3.0, 0.0, 0.0], about=[3.0, 0.0, 0.0]).tolist() == [0.0, 10.0, 0.0, 0.0, 0.0, 0.0]
    assert rf.wrench([0.0, 0.0, 0.0], moment=[5.0, 6.0, -7.0], at=[1.0, 2.0, 3.0], about=[-4.0, 9.0, 2.0]).tolist() == [0.0, 0.0, 0.0, 5.0, 6.0, -7.0]


def test_a_shifted_reference_point_adds_the_translation_term_and_nothing_else():
    w = rf.wrench([0.0, 0.0, 2.0], moment=[1.0, 0.0, 0.0], at=[0.0, 0.0, 0.0])
    q = rf.about(w, [0.0, 0.0, 0.0], [0.0, 5.0, 0.0])                # about a point 5 mm along +y: (0, -5, 0) x (0, 0, 2) = (-10, 0, 0)
    assert q.tolist() == [0.0, 0.0, 2.0, -9.0, 0.0, 0.0]
    assert np.allclose(rf.about(q, [0.0, 5.0, 0.0], [0.0, 0.0, 0.0]), w)
    pilot = [2.0, 60.0, 0.5]
    f, m = rf.pilot_load(w, [0.0, 0.0, 0.0], pilot)
    assert np.allclose(m, [1.0 - 60.0 * 2.0, 2.0 * 2.0, 0.0])        # M - pilot x F, component by component
    assert np.allclose(rf.wrench(f, moment=m, at=pilot), w)


def test_a_rotated_frame_turns_force_and_moment_together():
    Q = rotation([0.3, -0.5, 0.8])
    f, m, p, o = np.array([1.5, -2.0, 4.0]), np.array([5.0, 6.0, -7.0]), np.array([0.3, 7.0, -1.2]), np.array([10.0, -20.0, 5.0])
    w = rf.wrench(f, moment=m, at=p, about=o)
    assert np.allclose(rf.wrench(Q @ f, moment=Q @ m, at=Q @ p, about=Q @ o), np.concatenate([Q @ w[:3], Q @ w[3:]]))
    load = {"cf_force_vector_n": [0.0, 90.0, 0.0], "cf_moment_about_pin_nmm": [10.0, 0.0, -250.0], "aero_force_n": [2.0, 0.0, 6.0],
            "aero_moment_about_pin_nmm": [240.0, 6.0, 0.0]}
    frame = {"e1": Q[0], "e2": Q[1], "n": Q[2], "P": [0.0, 0.0, 0.0]}
    assert np.allclose(rf.external_wrench(load, frame)["components"], np.concatenate([Q @ [2.0, 90.0, 6.0], Q @ [250.0, 6.0, -250.0]]))
    with pytest.raises(ValueError, match="right-handed"):            # a mirrored layout is refused, not relabelled
        rf.external_wrench(load, {**frame, "n": -Q[2]})


# ---------------------------------------------------------------- what a force-distributing coupling puts on its nodes
def test_coupling_forces_on_a_square_are_the_hand_values():
    arms = np.array([[1.0, 1.0, 0.0], [-1.0, 1.0, 0.0], [-1.0, -1.0, 0.0], [1.0, -1.0, 0.0]])
    f = rf.coupling_forces(arms, [0.0, 0.0, 0.0], [0.0, 0.0, 8.0])     # sum r^2 = 8, so each node gets (-y, x, 0)
    assert np.allclose(f, [[-1.0, 1.0, 0.0], [-1.0, -1.0, 0.0], [1.0, -1.0, 0.0], [1.0, 1.0, 0.0]])
    f = rf.coupling_forces(arms, [0.0, 12.0, 4.0], [0.0, 0.0, 0.0])    # a force through the pilot: equal shares, no couple
    assert np.allclose(f, [[0.0, 3.0, 1.0]] * 4)


def test_coupling_forces_carry_the_force_and_the_moment_about_the_pilot():
    arms = grid([6000.0, 2000.0, 100.0])
    force, moment = np.array([2.0, 90.0, 6.0]), np.array([90.0, 20.0, -420.0])
    f = rf.coupling_forces(arms, force, moment)
    assert np.allclose(rf.resultant(arms, f), np.concatenate([force, moment]))
    with pytest.raises(ValueError, match="centroid"):                 # arms are taken from the pilot at the nodes' centroid
        rf.coupling_forces(arms + [1.0, 0.0, 0.0], force, moment)
    with pytest.raises(ValueError, match="moment"):                   # nodes on one line cannot carry a couple about it
        rf.coupling_forces([[0.0, -1.0, 0.0], [0.0, 1.0, 0.0]], force, [0.0, 5.0, 0.0])


# ---------------------------------------------------------------- the balance a rotated patch has to pass
def balance(wrench, pilot, load_at, second_moments, turn, travel, arms_of="undeformed"):
    """Applied against reacted, as the contact tool compares them, for a model that is in equilibrium except for how
    its coupling spreads the load: the stub end moves as a rigid body, the load sits on a rigid arm from the pilot."""
    wrench, pilot, load_at = (np.asarray(v, dtype=float) for v in (wrench, pilot, load_at))
    force, moment = rf.pilot_load(wrench, [0.0, 0.0, 0.0], load_at)
    arms = grid(second_moments)
    R = rotation(turn) if np.any(turn) else np.eye(3)
    moved = pilot + travel
    nodes, load_now = moved + arms @ R.T, moved + R @ (load_at - pilot)
    at_pilot = moment + np.cross(load_now - moved, force)             # what the arm puts on the pilot in the displaced state
    f = rf.coupling_forces(nodes - moved if arms_of == "displaced" else arms, force, at_pilot)
    applied, reacted = rf.wrench(force, moment=moment, at=load_now), rf.resultant(nodes, f)    # the solid passes on what it receives
    scales = float(np.linalg.norm(force)), max(float(np.linalg.norm(wrench[3:])), 1.0)
    second = rf.compare(rf.about(applied, [0.0, 0.0, 0.0], rf.SECOND_POINT), rf.about(reacted, [0.0, 0.0, 0.0], rf.SECOND_POINT), *scales, EQ)
    return rf.compare(applied, reacted, *scales, EQ), second


# round numbers of no design: a pull of 90 N with small side forces, couples of a few hundred N.mm, a patch that has turned 0.08 rad
WRENCH = [2.0, 90.0, 6.0, 250.0, 6.0, -270.0]
PATCH = dict(second_moments=[6000.0, 2000.0, 100.0], turn=[0.08, 0.003, 0.0], travel=[0.0, 0.2, 4.0])
AFT = dict(wrench=WRENCH, pilot=[3.0, 60.0, 0.0], load_at=[-2.0, 30.0, 0.0], **PATCH)        # coupled patch aft of the load line
FORE = {**AFT, "pilot": [-7.0, 60.0, 0.0]}                                                    # the same patch ahead of it


def test_a_linear_coupling_on_a_rotated_patch_is_rejected_with_a_couple_about_the_span_axis():
    first, second = balance(**AFT)
    assert first["failed"] == ["My"] and second["failed"] == ["My"]
    # couple at the load node (70, -6, -30); at the pilot Mz = -30 - 5 x 90 + 30 x 2 = -420 N.mm. To first order the coupling adds
    # -theta_x * Mz * Jyy / (Jxx + Jyy) = 0.08 x 420 x 2000 / 8000 = 8.4 N.mm about the span axis, against a limit of 0.02 x 368 = 7.36
    assert first["error"][4] == pytest.approx(8.4, abs=0.4) and first["limit"][4] == pytest.approx(7.36, abs=0.01)
    assert np.allclose(first["error"][:3], 0.0, atol=1e-9)             # the forces balance: this is a pure couple,
    assert np.allclose(first["error"], second["error"], atol=1e-9)     # the same about both points


def test_the_spurious_couple_changes_sign_with_the_side_the_patch_lies_on_and_vanishes_without_rotation():
    # pilot Mz = -30 + 5 x 90 + 30 x 2 = +480 N.mm: -0.08 x 480 x 2000 / 8000 = -9.6 N.mm
    assert balance(**FORE)[0]["error"][4] == pytest.approx(-9.6, abs=0.4)
    still = balance(**{**AFT, "turn": [0.0, 0.0, 0.0]})                # travel alone is covered by the displaced load point
    assert still[0]["ok"] and still[1]["ok"] and np.abs(still[0]["error"]).max() < 1e-9


def test_arms_of_the_displaced_patch_close_the_balance_within_the_declared_tolerance():
    for case in (AFT, FORE):
        first, second = balance(**case, arms_of="displaced")
        assert first["ok"] and second["ok"] and np.abs(first["error"]).max() < 1e-9


# ---------------------------------------------------------------- why a run ended
def test_a_solve_that_stopped_unconverged_is_a_convergence_failure_even_when_the_log_mentions_memory():
    log = ("Total memory required by all processes = 5432 MB\n *** ERROR ***\n Solution not converged at time 1.87035062 (load step 2 substep 9).\n"
           "  Run terminated.\n")
    exited = "MapdlExitedError: MAPDL server connection terminated unexpectedly ... *might* have died because it ... ran out of memory"
    assert rf.failure_class(exited, log).startswith("nonlinear convergence")
    assert rf.failure_class(exited, "Total memory required = 5432 MB\n *** ERROR ***\n There is not enough memory for the sparse solver").startswith("process or resource")
    assert rf.failure_class("RuntimeError: the assembled load is not the intended one: ['My'] / []", "").startswith("load check")
    assert rf.failure_class(exited, " ANSYS LICENSE MANAGER ERROR: Capability does not exist").startswith("process or resource")
    assert rf.failure_class(exited, "nothing of note").startswith("unclassified")
