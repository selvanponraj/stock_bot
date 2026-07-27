from ib_insync import IB, MarketOrder, Stock

# 1. Initialize and connect to TWS or IB Gateway
ib = IB()
# Port 7497 = TWS Paper / Port 7496 = TWS Live (Gateway: 4001/4002)
ib.connect("127.0.0.1", 7497, clientId=1)

# 2. Define and qualify the target stock contract
# Example: NovaGold Resources (NG) on SMART exchange
contract = Stock("NG", "SMART", "USD", primaryExchange="AMEX")
ib.qualifyContracts(contract)

# 3. Create a Market Order ('BUY' or 'SELL', quantity)
action = "BUY"
quantity = 100
order = MarketOrder(action, quantity)

# 4. Submit the market order to IBKR
trade = ib.placeOrder(contract, order)
print(f"Order submitted. Order ID: {trade.order.orderId}")

# 5. Wait for the order to fill and check status
while not trade.isDone():
    ib.sleep(0.5)

# 6. Output execution results
if trade.orderStatus.status == "Filled":
    print(
        f"SUCCESS: {trade.orderStatus.filled} shares of {contract.symbol} "
        f"filled at avg price of ${trade.orderStatus.avgFillPrice:.2f}"
    )
else:
    print(f"Order status: {trade.orderStatus.status}")

# Disconnect session
ib.disconnect()