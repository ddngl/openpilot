"""
Copyright (c) 2021-, Haibin Wen, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.
"""
from openpilot.cereal import log

from opendbc.car import structs
from openpilot.common.params import Params


class LagdToggle:
  def __init__(self, CP: structs.CarParams):
    self.CP = CP
    self.params = Params()
    self.lag = 0.0

    self.lagd_toggle = self.params.get_bool("LagdToggle")
    self.software_delay = self.params.get("LagdToggleDelay", return_default=True)

  def read_params(self) -> None:
    self.lagd_toggle = self.params.get_bool("LagdToggle")
    self.software_delay = self.params.get("LagdToggleDelay", return_default=True)

  def update(self, lag_msg: log.LiveDelayData) -> None:
    self.read_params()

    if not self.lagd_toggle:
      steer_actuator_delay = self.CP.steerActuatorDelay
      delay = self.software_delay
      self.lag = (steer_actuator_delay + delay)
      self.params.put("LagdValueCache", self.lag)
      return

    # Only trust the live estimate once it has actually converged and is in a
    # sane range. Until then the estimator reports lateralDelay ~= 0 with
    # status "unestimated"; feeding that 0 to the model/controller removes all
    # steer-delay compensation and makes the car overshoot and weave in curves
    # (observed on MG Marvel R: status stayed "unestimated" for a full drive).
    # Fall back to the car's fixed steerActuatorDelay in that case.
    lateral_delay = lag_msg.liveDelay.lateralDelay
    if lag_msg.liveDelay.status == 'estimated' and 0.05 <= lateral_delay <= 0.6:
      self.lag = lateral_delay
    else:
      self.lag = self.CP.steerActuatorDelay
    self.params.put("LagdValueCache", self.lag)
