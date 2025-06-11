import time

import pytest

from cts_chamber import (
    CTSChamber,
)


def test_temperature_setpoint(cts_chamber: CTSChamber):
    SETPOINT = 25.0

    cts_chamber.set_temperature(SETPOINT)

    _, setpoint = cts_chamber.get_temperature()

    assert isinstance(setpoint, float)
    assert setpoint == SETPOINT

@pytest.mark.skipif(
    "config.getvalue('hil')", reason="Not valid for hardware-in-the-loop"
)
def test_temperature(cts_chamber: CTSChamber, mock_cts_chamber):
    SETPOINT = 25.0
    CURRENT = 20.0

    cts_chamber.set_temperature(SETPOINT)
    mock_cts_chamber.set_current_temperature(CURRENT)

    current, setpoint = cts_chamber.get_temperature()

    assert isinstance(current, float)
    assert isinstance(setpoint, float)
    assert current == CURRENT
    assert setpoint == SETPOINT

def test_start_stop(cts_chamber: CTSChamber):
    cts_chamber.start()
    state = cts_chamber.get_state()
    assert state.running

    time.sleep(5)

    cts_chamber.stop()
    state = cts_chamber.get_state()
    assert not state.running
