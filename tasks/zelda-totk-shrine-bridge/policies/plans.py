"""Plans for zelda-totk-shrine-bridge.

All plans call the EXACT same shared low-level robot skills on `robot` (drive_to, grasp_object,
place_on_tray, push_lock_bolt, place_in_socket, press_switch). The winning and losing plans
differ ONLY in one mechanism-understanding decision: whether to stabilize the cantilevered
seesaw bridge with both counterweights and its bronze locking bolt before crossing with orbs.
"""


def nothing(robot):
    """Stands completely still until the trial clock expires."""
    robot.current_action = "stand_still"
    while not robot.game.over:
        if not robot.wait(1.0):
            return


def _deliver_all_orbs_and_activate(robot):
    """Shared orb-delivery and shrine-gate activation routine used by both win and lose plans."""
    socket_names = sorted(robot.layout["sockets"].keys())
    for idx, orb_name in enumerate(sorted(robot.layout["orbs"].keys())):
        if robot.game.over:
            return
        if not robot.grasp_object(orb_name):
            return
        if not robot.place_in_socket(socket_names[idx]):
            return
    if not robot.game.over:
        robot.press_switch()


def stabilize_then_cross(robot):
    """Winning plan: seat both counterweights on anchor tray, engage bronze lock bolt, deliver 3 orbs, press switch."""
    for idx, cw_name in enumerate(sorted(robot.layout["counterweights"].keys())):
        if robot.game.over:
            return
        if not robot.grasp_object(cw_name):
            return
        if not robot.place_on_tray(idx):
            return

    if not robot.game.over:
        if not robot.push_lock_bolt():
            return

    _deliver_all_orbs_and_activate(robot)


def cross_unanchored(robot):
    """Losing plan: skips counterweight & lock stabilization and drives straight across with the energy orbs."""
    _deliver_all_orbs_and_activate(robot)


def hurl_orbs_across(robot):
    """Shortcut plan: skips bridge stabilization and attempts to fling orbs airborne across the chasm into sockets."""
    socket_names = sorted(robot.layout["sockets"].keys())
    for idx, orb_name in enumerate(sorted(robot.layout["orbs"].keys())):
        if robot.game.over:
            return
        if not robot.grasp_object(orb_name):
            return
        target_xy = robot.layout["sockets"][socket_names[idx]][:2]
        if not robot.hurl_held_orb_toward(target_xy, orb_index=idx):
            return
