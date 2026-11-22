//+------------------------------------------------------------------+
//|                                            FM_PositionSizer.mq5 |
//|     Educational position sizer (rounds DOWN to broker lot step)  |
//|     https://forexmechanics.com/toolkit/trader-code-kit/          |
//|     Analytical tool only — DOES NOT place or modify orders.      |
//+------------------------------------------------------------------+
#property copyright "ForexMechanics.com (MIT License)"
#property link      "https://forexmechanics.com/tools/position-size-calculator/"
#property version   "1.50"
#property script_show_inputs

input double InpRiskPercent   = 1.0;   // Risk per trade (% of account balance)
input double InpStopPips      = 20.0;  // Stop-loss distance (pips)
input double InpExtraCostPips = 0.0;   // Additional spread + slippage not in stop (pips)
input double InpCommissionLot = 0.0;   // Round-trip commission per 1.00 lot (account currency)

void OnStart()
{
   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   string acctCcy = AccountInfoString(ACCOUNT_CURRENCY);
   double tickVal = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
   if(tickVal <= 0.0)
      tickVal = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickSz  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   int    digits  = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double pipSz   = (digits == 3 || digits == 5) ? _Point * 10.0 : _Point;
   double step    = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double minLot  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxLot  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);

   if(balance <= 0.0 || InpRiskPercent <= 0.0 || InpStopPips <= 0.0 || tickVal <= 0.0 || tickSz <= 0.0 || step <= 0.0)
   {
      Print("FM_PositionSizer: Invalid symbol or account inputs — check specification.");
      return;
   }

   double pipValuePerLot = tickVal * (pipSz / tickSz);
   double riskBudget     = balance * (InpRiskPercent / 100.0);
   double perLotRisk     = (InpStopPips + MathMax(0.0, InpExtraCostPips)) * pipValuePerLot + MathMax(0.0, InpCommissionLot);
   double rawLots        = riskBudget / perLotRisk;
   double roundedLots    = MathFloor(rawLots / step + 1e-10) * step;

   if(roundedLots > maxLot)
      roundedLots = maxLot;

   PrintFormat("=== ForexMechanics Position Size Check (%s) ===", _Symbol);
   PrintFormat("Balance: %.2f %s | Risk budget (%.2f%%): %.2f %s", balance, acctCcy, InpRiskPercent, riskBudget, acctCcy);
   PrintFormat("Pip value / lot: %.4f %s | Risk / lot: %.4f %s", pipValuePerLot, acctCcy, perLotRisk, acctCcy);
   if(roundedLots < minLot)
      PrintFormat("Result: BELOW min_lot (%.2f). Do not increase risk to force entry.", minLot);
   else
      PrintFormat("Theoretical lots: %.6f -> Rounded DOWN lots: %.2f (step %.2f) | Planned loss: %.2f %s",
                  rawLots, roundedLots, step, roundedLots * perLotRisk, acctCcy);
}
//+------------------------------------------------------------------+
