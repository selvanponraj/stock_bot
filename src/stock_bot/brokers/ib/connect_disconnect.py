# src/stock_bot/brokers/ib/connect_disconnect.py

import asyncio
import logging
from ib_insync import IB
from stock_bot.config.settings import ib_settings

logger = logging.getLogger(__name__)
_ib = IB()

_CONNECT_TIMEOUT = 10
_SYNC_REQUEST_TIMEOUT = 10


async def _run_initial_sync(ib: IB, account: str) -> None:
    accounts = ib.client.getAccounts()
    reqs: dict[str, object] = {
        "positions": ib.reqPositionsAsync(),
    }
    if ib.client.serverVersion() >= 0:
        reqs["open orders"] = ib.reqOpenOrdersAsync()
    if ib.client.serverVersion() >= 150:
        reqs["completed orders"] = ib.reqCompletedOrdersAsync(False)
    if account:
        reqs["account updates"] = ib.reqAccountUpdatesAsync(account)
    if len(accounts) <= ib.MaxSyncedSubAccounts:
        for acc in accounts:
            reqs[f"account updates for {acc}"] = ib.reqAccountUpdatesMultiAsync(acc)

    tasks = [asyncio.wait_for(req, _SYNC_REQUEST_TIMEOUT) for req in reqs.values()]
    responses = await asyncio.gather(*tasks, return_exceptions=True)
    for name, resp in zip(reqs, responses):
        if isinstance(resp, asyncio.TimeoutError):
            logger.warning("IBKR sync request timed out during connect: %s", name)
        elif isinstance(resp, Exception):
            logger.warning("IBKR sync request failed during connect: %s (%s)", name, resp)

    try:
        await asyncio.wait_for(ib.reqExecutionsAsync(), _SYNC_REQUEST_TIMEOUT)
    except asyncio.TimeoutError:
        logger.warning("IBKR sync request timed out during connect: executions")
    except Exception as exc:
        logger.warning("IBKR sync request failed during connect: executions (%s)", exc)


async def connect_ib_async() -> IB:
    if _ib.isConnected():
        logger.debug("IBKR already connected")
        return _ib

    logger.info(
        "Connecting to IBKR at %s:%s (client_id=%s)",
        ib_settings.host,
        ib_settings.port,
        ib_settings.client_id,
    )

    try:
        await _ib.client.connectAsync(
            ib_settings.host,
            ib_settings.port,
            ib_settings.client_id,
            _CONNECT_TIMEOUT,
        )

        if _ib.wrapper.clientId == 0:
            _ib.reqAutoOpenOrders(True)

        account = ib_settings.account
        accounts = _ib.client.getAccounts()
        if not account and len(accounts) == 1:
            account = accounts[0]

        await _run_initial_sync(_ib, account)

        if not _ib.client.isReady():
            raise ConnectionError("Socket connection broken while connecting")

        logger.info("IBKR connection ready (partial sync tolerated if needed)")
        _ib.connectedEvent.emit()
        return _ib
    except BaseException:
        _ib.disconnect()
        raise


def connect_ib() -> IB:
    if not _ib.isConnected():
        logger.info(
            "Connecting to IBKR at %s:%s (client_id=%s)",
            ib_settings.host,
            ib_settings.port,
            ib_settings.client_id,
        )
        _ib.connect(
            ib_settings.host,
            ib_settings.port,
            clientId=ib_settings.client_id,
            timeout=_CONNECT_TIMEOUT,
        )
    else:
        logger.debug("IBKR already connected")

    return _ib


def disconnect_ib() -> None:
    if _ib.isConnected():
        logger.info("Disconnecting from IBKR")
        _ib.disconnect()
    else:
        logger.debug("disconnect_ib called but IBKR was not connected")
