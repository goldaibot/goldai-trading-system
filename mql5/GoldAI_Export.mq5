// Research-only exporter. No order placement.
#property script_show_inputs
input int BarsToExport = 1000;
input int BrokerUtcOffsetHours = 0;

void OnStart()
{
   if(BarsToExport < 1 || BrokerUtcOffsetHours < -14 || BrokerUtcOffsetHours > 14)
   {
      Print("Invalid export settings");
      return;
   }
   MqlRates rates[];
   int count = CopyRates(_Symbol, _Period, 1, BarsToExport, rates);
   if(count <= 0) { Print("CopyRates failed: ", GetLastError()); return; }
   int file = FileOpen("GoldAI_" + _Symbol + ".csv", FILE_WRITE|FILE_CSV|FILE_ANSI, ',');
   if(file == INVALID_HANDLE) { Print("FileOpen failed: ", GetLastError()); return; }
   FileWrite(file, "time", "open", "high", "low", "close");
   for(int i = 0; i < count; i++)
   {
      MqlDateTime dt;
      TimeToStruct(rates[i].time - BrokerUtcOffsetHours * 3600, dt);
      string stamp = StringFormat("%04d-%02d-%02dT%02d:%02d:%02dZ",
                                  dt.year, dt.mon, dt.day, dt.hour, dt.min, dt.sec);
      FileWrite(file, stamp, DoubleToString(rates[i].open, _Digits),
                DoubleToString(rates[i].high, _Digits), DoubleToString(rates[i].low, _Digits),
                DoubleToString(rates[i].close, _Digits));
   }
   FileClose(file);
   Print("Exported ", count, " closed bars to MQL5/Files");
}
