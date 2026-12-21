"""Starting the coordinator for a channel energy scan, on zigpy-znp's own code."""

from __future__ import annotations

from unittest.mock import AsyncMock, Mock

import pytest
from zigpy.exceptions import FormationFailure
from zigpy_znp.api import ZNP
import zigpy_znp.commands as c
from zigpy_znp.commands.app_config import BDBCommissioningMode, BDBCommissioningStatus
import zigpy_znp.config as conf
import zigpy_znp.types as t

from custom_components.z2m.coordinator import _accept_restored_network


def radio(status: BDBCommissioningStatus) -> ZNP:
    """A Z-Stack 3 radio that answers the start request with `status`."""
    znp = ZNP(conf.CONFIG_SCHEMA({"device": {"path": "/dev/null"}}))
    znp.version = 3.30

    async def request(request, **kwargs):
        for answer in (
            c.AppConfig.BDBCommissioningNotification.Callback(
                Status=status,
                Mode=BDBCommissioningMode.NONE,
                RemainingModes=BDBCommissioningMode.NONE,
            ),
            c.ZDO.StateChangeInd.Callback(State=t.DeviceState.StartedAsCoordinator),
        ):
            znp.frame_received(answer.to_frame())

    znp.request = request
    znp.nvram = Mock(
        osal_read=AsyncMock(return_value=Mock(nwkLogicalChannel=11, nwkPanId=0x1234))
    )
    return znp


async def test_a_restored_network_is_a_started_network() -> None:
    znp = radio(BDBCommissioningStatus.NetworkRestored)
    _accept_restored_network(znp)
    await znp.start_network()


async def test_a_real_failure_still_stops_the_scan() -> None:
    znp = radio(BDBCommissioningStatus.NoNetwork)
    _accept_restored_network(znp)
    with pytest.raises(FormationFailure):
        await znp.start_network()
