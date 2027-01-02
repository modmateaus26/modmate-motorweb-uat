const vehicles = {
  Audi:{
    "A1 1.4 TFSI":{"2011–2018":["1.4 TFSI turbo petrol",90]},"A1 40 TFSI":{"2019–2024":["2.0 TFSI turbo petrol",147]},
    "A3 1.8 TFSI":{"2008–2013":["1.8 TFSI turbo petrol",118]},"A3 2.0 TFSI":{"2013–2020":["2.0 TFSI turbo petrol",140],"2021–2024":["2.0 TFSI turbo petrol",140]},
    "S3":{"2007–2012":["2.0 TFSI turbo petrol",188],"2014–2016":["2.0 TFSI turbo petrol",206],"2017–2020":["2.0 TFSI turbo petrol",213],"2021–2024":["2.0 TFSI turbo petrol",228]},
    "RS3":{"2015–2016":["2.5 TFSI turbo petrol",270],"2017–2020":["2.5 TFSI turbo petrol",294],"2022–2024":["2.5 TFSI turbo petrol",294]},
    "A4 2.0 TFSI":{"2008–2015":["2.0 TFSI turbo petrol",155],"2016–2024":["2.0 TFSI turbo petrol",185]},"S4":{"2009–2016":["3.0 V6 supercharged petrol",245],"2017–2024":["3.0 V6 turbo petrol",260]},
    "RS4":{"2006–2008":["4.2 V8 petrol",309],"2013–2015":["4.2 V8 petrol",331],"2018–2024":["2.9 V6 twin-turbo petrol",331]},
    "A5 2.0 TFSI":{"2008–2016":["2.0 TFSI turbo petrol",155],"2017–2024":["2.0 TFSI turbo petrol",185]},"S5":{"2008–2016":["3.0 V6 supercharged petrol",245],"2017–2024":["3.0 V6 turbo petrol",260]},
    "RS5":{"2010–2015":["4.2 V8 petrol",331],"2018–2024":["2.9 V6 twin-turbo petrol",331]},"S6":{"2012–2018":["4.0 V8 twin-turbo petrol",331]},"RS6":{"2013–2018":["4.0 V8 twin-turbo petrol",412],"2020–2024":["4.0 V8 twin-turbo petrol",441]},
    "S7":{"2012–2018":["4.0 V8 twin-turbo petrol",331]},"RS7":{"2014–2018":["4.0 V8 twin-turbo petrol",412],"2020–2024":["4.0 V8 twin-turbo petrol",441]},
    "TT 2.0 TFSI":{"2007–2014":["2.0 TFSI turbo petrol",155],"2015–2023":["2.0 TFSI turbo petrol",169]},"TTS":{"2008–2014":["2.0 TFSI turbo petrol",200],"2015–2023":["2.0 TFSI turbo petrol",210]},"TT RS":{"2010–2014":["2.5 TFSI turbo petrol",250],"2017–2023":["2.5 TFSI turbo petrol",294]},
    "SQ5":{"2013–2017":["3.0 V6 twin-turbo diesel",230],"2018–2024":["3.0 V6 turbo petrol",260]},"Q7 3.0 TDI":{"2010–2024":["3.0 V6 turbo diesel",200]}
  },
  BMW:{"M140i":{"2016–2019":["3.0 B58 turbo petrol",250]},"330i":{"2016–2023":["2.0 B48 turbo petrol",185]}},
  Ford:{"Falcon XR6 Turbo":{"2008–2016":["4.0 Barra turbo petrol",270]},"Mustang GT":{"2015–2023":["5.0 V8 petrol",306]},"Ranger":{"2015–2022":["3.2 turbo diesel",147]}},
  Holden:{
    "Commodore Executive V6":{"1997–2002":["3.8 V6 petrol",147],"2002–2006":["3.8 V6 petrol",152]},"Commodore SV6":{"2006–2013":["3.6 V6 petrol",195],"2013–2017":["3.6 V6 petrol",210]},
    "Commodore SS":{"1999–2002":["5.7 V8 petrol",220],"2002–2006":["5.7/6.0 V8 petrol",250],"2006–2013":["6.0 V8 petrol",270],"2013–2015":["6.0 V8 petrol",270],"2015–2017":["6.2 V8 petrol",304]},
    "Commodore SS-V Redline":{"2010–2013":["6.0 V8 petrol",270],"2013–2015":["6.0 V8 petrol",270],"2015–2017":["6.2 V8 petrol",304]},
    "Commodore VXR ZB":{"2018–2020":["3.6 V6 petrol AWD",235]},"Calais V V6":{"2006–2013":["3.6 V6 petrol",195],"2013–2017":["3.6 V6 petrol",210]},"Caprice V8":{"2006–2017":["6.0/6.2 V8 petrol",270]},
    "Monaro CV8":{"2001–2006":["5.7 V8 petrol",260]},"Ute SS":{"2000–2007":["5.7/6.0 V8 petrol",250],"2007–2017":["6.0/6.2 V8 petrol",270]},
    "Astra VXR":{"2006–2010":["2.0 turbo petrol",177],"2015–2018":["2.0 turbo petrol",206]},"Cruze SRi-V":{"2011–2016":["1.4 turbo petrol",103]},
    "Colorado":{"2012–2016":["2.8 turbo diesel",147],"2017–2020":["2.8 turbo diesel",147]},"Trailblazer":{"2017–2020":["2.8 turbo diesel",147]}
  },
  HSV:{
    "Clubsport VT–VZ":{"1997–2006":["5.0/5.7/6.0 V8 petrol",285]},"Clubsport R8 VE":{"2006–2013":["6.2 V8 petrol",325]},"Clubsport R8 Gen-F":{"2013–2015":["6.2 V8 petrol",340]},"Clubsport R8 LSA":{"2015–2017":["6.2 supercharged V8 petrol",400]},
    "GTS VT–VZ":{"1999–2006":["5.7/6.0 V8 petrol",297]},"GTS VE":{"2006–2013":["6.2 V8 petrol",325]},"GTS Gen-F":{"2013–2017":["6.2 supercharged V8 petrol",430]},"GTSR":{"2017":["6.2 supercharged V8 petrol",435]},"GTSR W1":{"2017":["6.2 supercharged V8 petrol",474]},
    "Maloo R8 VZ":{"2004–2007":["6.0 V8 petrol",297]},"Maloo R8 VE":{"2007–2013":["6.2 V8 petrol",325]},"Maloo R8 Gen-F":{"2013–2015":["6.2 V8 petrol",340]},"Maloo R8 LSA":{"2015–2017":["6.2 supercharged V8 petrol",400]},
    "Senator Signature VE":{"2006–2013":["6.2 V8 petrol",325]},"Senator Signature Gen-F":{"2013–2017":["6.2 supercharged V8 petrol",400]},"Grange WM/WN":{"2006–2016":["6.2 V8 petrol",340]},
    "Camaro 2SS":{"2018–2020":["6.2 V8 petrol",339]},"Camaro ZL1":{"2019–2020":["6.2 supercharged V8 petrol",477]},"Colorado SportsCat":{"2018–2020":["2.8 turbo diesel",147]}
  },
  Honda:{
    "Accord Euro CL9":{"2003–2008":["2.4 i-VTEC petrol",140]},"Accord Euro CU2":{"2008–2015":["2.4 i-VTEC petrol",148]},"Accord V6":{"2008–2012":["3.5 V6 petrol",202],"2013–2019":["3.5 V6 petrol",206]},"Accord VTi-LX":{"2018–2023":["1.5 turbo petrol",140]},
    "Civic VTi-R EK4":{"1996–2000":["1.6 VTEC petrol",118]},"Civic Sport FD2":{"2006–2011":["2.0 i-VTEC petrol",114]},"Civic RS":{"2016–2021":["1.5 turbo petrol",127],"2022–2024":["1.5 turbo petrol",131]},
    "Civic Type R EP3":{"2001–2005":["2.0 i-VTEC petrol",158]},"Civic Type R FN2":{"2007–2011":["2.0 i-VTEC petrol",148]},"Civic Type R FK2":{"2015–2017":["2.0 turbo petrol",228]},"Civic Type R FK8":{"2017–2021":["2.0 turbo petrol",228]},"Civic Type R FL5":{"2022–2024":["2.0 turbo petrol",235]},
    "Integra VTi-R DC2":{"1993–2001":["1.8 VTEC petrol",125]},"Integra Type R DC2":{"1999–2001":["1.8 VTEC petrol",141]},"Integra Type R DC5":{"2001–2004":["2.0 i-VTEC petrol",162]},"Integra Type S DC5":{"2004–2006":["2.0 i-VTEC petrol",154]},
    "S2000 AP1":{"1999–2003":["2.0 VTEC petrol",177]},"S2000 AP2":{"2004–2009":["2.2 VTEC petrol",177]},"Prelude VTi-R":{"1997–2001":["2.2 VTEC petrol",147]},"CR-Z":{"2011–2016":["1.5 hybrid petrol",100]},"NSX NA1":{"1991–2005":["3.0/3.2 V6 petrol",206]},"NSX NC1":{"2017–2022":["3.5 V6 twin-turbo hybrid",427]}
  },
  Hyundai:{"i30 N":{"2018–2023":["2.0 turbo petrol",202]},"i30":{"2017–2023":["1.6 turbo petrol",150]}},
  Jeep:{"Grand Cherokee":{"2011–2021":["5.7 HEMI V8 petrol",259],"2014–2021":["3.0 V6 turbo diesel",184]}},
  Mazda:{"MX-5":{"2015–2023":["2.0 petrol",135]},"Mazda 3 MPS":{"2009–2013":["2.3 turbo petrol",190]}},
  Mercedes:{"A45 AMG":{"2013–2018":["2.0 turbo petrol",280]},"C300":{"2015–2021":["2.0 turbo petrol",180]}},
  Mitsubishi:{"Lancer Evolution X":{"2008–2015":["2.0 turbo petrol",217]},"Triton":{"2015–2023":["2.4 turbo diesel",133]}},
  Nissan:{"GT-R":{"2009–2021":["3.8 twin-turbo petrol",357]},"370Z":{"2009–2020":["3.7 V6 petrol",245]},"Navara":{"2015–2023":["2.3 turbo diesel",140]}},
  Subaru:{"WRX":{"2015–2021":["2.0 turbo petrol",197]},"BRZ":{"2012–2023":["2.0/2.4 petrol",147]}},
  Toyota:{"GR Yaris":{"2020–2024":["1.6 turbo petrol",200]},"GR Supra":{"2019–2024":["3.0 turbo petrol",285]},"86":{"2012–2023":["2.0/2.4 petrol",147]},"LandCruiser 200":{"2007–2021":["4.5 twin-turbo diesel",200]}},
  Volkswagen:{
    "Golf GTI Mk5":{"2005–2009":["2.0 TFSI turbo petrol",147]},"Golf GTI Mk6":{"2009–2013":["2.0 TSI turbo petrol",155]},"Golf GTI Mk7":{"2013–2017":["2.0 TSI turbo petrol",162]},"Golf GTI Mk7.5":{"2017–2020":["2.0 TSI turbo petrol",180]},"Golf GTI Mk8":{"2021–2024":["2.0 TSI turbo petrol",180]},
    "Golf R32 Mk5":{"2006–2009":["3.2 VR6 petrol",184]},"Golf R Mk6":{"2010–2013":["2.0 TSI turbo petrol",188]},"Golf R Mk7":{"2014–2017":["2.0 TSI turbo petrol",206]},"Golf R Mk7.5":{"2017–2020":["2.0 TSI turbo petrol",213]},"Golf R Mk8":{"2022–2024":["2.0 TSI turbo petrol",235]},
    "Polo GTI 6R":{"2011–2014":["1.4 turbo/supercharged petrol",132]},"Polo GTI 6C":{"2015–2017":["1.8 TSI turbo petrol",141]},"Polo GTI AW":{"2018–2024":["2.0 TSI turbo petrol",147]},
    "Scirocco R":{"2012–2017":["2.0 TSI turbo petrol",188]},"Passat 206TSI":{"2016–2022":["2.0 TSI turbo petrol",206]},"Arteon 206TSI":{"2017–2023":["2.0 TSI turbo petrol",206]},"T-Roc R":{"2022–2024":["2.0 TSI turbo petrol",221]},"Tiguan R":{"2022–2024":["2.0 TSI turbo petrol",235]},
    "Amarok V6 TDI":{"2017–2022":["3.0 V6 turbo diesel",190],"2023–2024":["3.0 V6 turbo diesel",184]},"Touareg V6 TDI":{"2011–2018":["3.0 V6 turbo diesel",180],"2019–2024":["3.0 V6 turbo diesel",210]}
  }
};
// Expanded Australian-market model coverage. Kept separate from the core list so
// future model additions remain easy to review and maintain.
const expandedVehicles={
  Audi:{
    "A1 35 TFSI":{"2019–2024":["1.5 TFSI turbo petrol",110]},"A3 1.4 TFSI":{"2013–2020":["1.4 TFSI turbo petrol",110]},"A3 35 TFSI":{"2021–2024":["1.5 TFSI turbo petrol",110]},
    "A4 45 TFSI":{"2016–2024":["2.0 TFSI turbo petrol",185]},"A6 45 TFSI":{"2019–2024":["2.0 TFSI turbo petrol",180]},"A6 55 TFSI":{"2019–2024":["3.0 V6 turbo petrol",250]},
    "Q3 40 TFSI":{"2019–2024":["2.0 TFSI turbo petrol",132]},"RS Q3":{"2014–2018":["2.5 TFSI turbo petrol",250],"2020–2024":["2.5 TFSI turbo petrol",294]},"Q5 45 TFSI":{"2017–2024":["2.0 TFSI turbo petrol",183]},"SQ7":{"2020–2024":["4.0 V8 twin-turbo petrol",373]}
  },
  BMW:{
    "M135i":{"2013–2016":["3.0 N55 turbo petrol",235],"2020–2024":["2.0 B48 turbo petrol",225]},"M240i":{"2016–2021":["3.0 B58 turbo petrol",250],"2022–2024":["3.0 B58 turbo petrol",285]},
    "320i":{"2012–2018":["2.0 turbo petrol",135],"2019–2024":["2.0 B48 turbo petrol",135]},"340i":{"2016–2019":["3.0 B58 turbo petrol",240]},"M340i":{"2019–2024":["3.0 B58 turbo petrol",285]},
    "M3":{"2007–2013":["4.0 V8 petrol",309],"2014–2020":["3.0 twin-turbo petrol",317],"2021–2024":["3.0 twin-turbo petrol",353]},"M4":{"2014–2020":["3.0 twin-turbo petrol",317],"2021–2024":["3.0 twin-turbo petrol",353]},
    "430i":{"2016–2024":["2.0 B48 turbo petrol",185]},"M2":{"2016–2018":["3.0 turbo petrol",272],"2018–2021":["3.0 twin-turbo petrol",302],"2023–2024":["3.0 twin-turbo petrol",338]},"X3 M40i":{"2018–2024":["3.0 B58 turbo petrol",265]}
  },
  Ford:{
    "Falcon XR6":{"2002–2008":["4.0 Barra petrol",190],"2008–2016":["4.0 Barra petrol",195]},"Falcon XR8":{"2002–2010":["5.4 V8 petrol",290],"2014–2016":["5.0 supercharged V8 petrol",335]},
    "Falcon G6E Turbo":{"2008–2016":["4.0 Barra turbo petrol",270]},"Falcon F6":{"2004–2008":["4.0 Barra turbo petrol",270],"2008–2014":["4.0 Barra turbo petrol",310]},"Falcon GT F":{"2014":["5.0 supercharged V8 petrol",351]},
    "Mustang EcoBoost":{"2015–2023":["2.3 turbo petrol",233],"2024":["2.3 turbo petrol",232]},"Mustang GT S650":{"2024":["5.0 V8 petrol",347]},"Mustang Dark Horse":{"2024":["5.0 V8 petrol",349]},
    "Focus ST":{"2012–2018":["2.0 turbo petrol",184],"2020–2023":["2.3 turbo petrol",206]},"Focus RS":{"2016–2018":["2.3 turbo petrol",257]},"Fiesta ST":{"2013–2018":["1.6 turbo petrol",134],"2019–2023":["1.5 turbo petrol",147]},
    "Ranger 2.0 Bi-Turbo":{"2018–2022":["2.0 twin-turbo diesel",157],"2022–2024":["2.0 twin-turbo diesel",154]},"Ranger V6":{"2022–2024":["3.0 V6 turbo diesel",184]},"Ranger Raptor":{"2018–2022":["2.0 twin-turbo diesel",157],"2022–2024":["3.0 V6 twin-turbo petrol",292]}
  },
  Holden:{
    "Commodore V6 VT–VX":{"1997–2002":["3.8 V6 petrol",147]},"Commodore V6 VY–VZ":{"2002–2006":["3.6 V6 petrol",190]},"Commodore SV6 VZ":{"2004–2006":["3.6 V6 petrol",190]},
    "Calais V8 VT–VZ":{"1997–2006":["5.0/5.7 V8 petrol",250]},"Calais V8 VE":{"2006–2013":["6.0 V8 petrol",270]},"Calais V V8 VF":{"2013–2017":["6.0/6.2 V8 petrol",304]},
    "Statesman V8 WH–WK":{"1999–2004":["5.7 V8 petrol",245]},"Statesman V8 WL":{"2004–2006":["5.7/6.0 V8 petrol",260]},"Crewman SS":{"2003–2007":["5.7/6.0 V8 petrol",260]},
    "Torana LX V8":{"1976–1978":["5.0 V8 petrol",161]},"Commodore SS VN–VS":{"1989–1997":["5.0 V8 petrol",168]},"Commodore SS VT":{"1997–2000":["5.0/5.7 V8 petrol",220]},
    "Astra RS-V":{"2017–2019":["1.6 turbo petrol",147]},"Insignia VXR":{"2015–2017":["2.8 V6 turbo petrol AWD",239]},"Colorado 7":{"2012–2016":["2.8 turbo diesel",147]}
  },
  HSV:{
    "Clubsport VN–VS":{"1990–1997":["5.0 V8 petrol",185]},"Clubsport VT":{"1997–2000":["5.0/5.7 V8 petrol",250]},"Clubsport VX":{"2000–2002":["5.7 V8 petrol",255]},"Clubsport VY":{"2002–2004":["5.7 V8 petrol",285]},"Clubsport VZ":{"2004–2006":["5.7/6.0 V8 petrol",297]},
    "GTS VS":{"1995–1997":["5.7 V8 petrol",230]},"GTS VT":{"1997–2000":["5.7 V8 petrol",250]},"GTS Coupe":{"2001–2006":["5.7/6.0 V8 petrol",297]},"Coupe 4":{"2004–2006":["5.7 V8 petrol AWD",270]},
    "Maloo VS":{"1994–2000":["5.0 V8 petrol",185]},"Maloo R8 VY":{"2002–2004":["5.7 V8 petrol",285]},"Senator VT–VZ":{"1997–2006":["5.7/6.0 V8 petrol",297]},"W427":{"2008–2009":["7.0 V8 petrol",375]}
  },
  Honda:{
    "Civic VTi EG":{"1992–1995":["1.6 petrol",96]},"Civic VTi EK":{"1996–2000":["1.6 VTEC petrol",88]},"Civic VTi-L FD":{"2006–2011":["1.8 i-VTEC petrol",103]},"Civic VTi-L FB":{"2012–2016":["1.8 i-VTEC petrol",104]},
    "Civic VTi-LX FK":{"2016–2021":["1.5 turbo petrol",127]},"Civic e:HEV":{"2022–2024":["2.0 hybrid petrol",135]},"Integra GSi DC2":{"1993–2001":["1.8 petrol",107]},"Integra Luxury DC5":{"2001–2006":["2.0 i-VTEC petrol",118]},
    "Prelude Si VTEC":{"1993–1996":["2.2 VTEC petrol",137]},"Jazz VTi-S":{"2002–2008":["1.5 VTEC petrol",81],"2008–2014":["1.5 i-VTEC petrol",88]},"CR-V VTi-L Turbo":{"2017–2023":["1.5 turbo petrol",140]},"HR-V VTi-LX":{"2015–2021":["1.8 petrol",105]}
  },
  Hyundai:{
    "i20 N":{"2021–2024":["1.6 turbo petrol",150]},"i30 N Sedan":{"2021–2024":["2.0 turbo petrol",206]},"i30 N Line":{"2019–2024":["1.6 turbo petrol",150]},"Kona N":{"2021–2023":["2.0 turbo petrol",206]},"Kona N Line":{"2021–2024":["1.6 turbo petrol",146]},"Veloster Turbo":{"2013–2019":["1.6 turbo petrol",150]},"Genesis Coupe":{"2010–2016":["3.8 V6 petrol",255]}
  },
  Jeep:{
    "Grand Cherokee SRT":{"2012–2021":["6.4 HEMI V8 petrol",344]},"Grand Cherokee Trackhawk":{"2018–2021":["6.2 supercharged V8 petrol",522]},"Grand Cherokee 3.6":{"2011–2021":["3.6 V6 petrol",210]},"Wrangler 3.6":{"2012–2024":["3.6 V6 petrol",209]},"Wrangler Rubicon 2.0T":{"2019–2024":["2.0 turbo petrol",200]},"Gladiator":{"2020–2024":["3.6 V6 petrol",209]}
  },
  Kia:{
    "Stinger 330S/GT":{"2017–2023":["3.3 V6 twin-turbo petrol",274]},"Stinger 200S/GT-Line":{"2017–2023":["2.0 turbo petrol",182]},"Cerato GT":{"2019–2024":["1.6 turbo petrol",150]},"Picanto GT":{"2018–2024":["1.0 turbo petrol",74]},"Proceed GT":{"2014–2016":["1.6 turbo petrol",150]},"Sorento GT-Line Diesel":{"2015–2024":["2.2 turbo diesel",148]}
  },
  Mazda:{
    "MX-5 NA":{"1989–1998":["1.6/1.8 petrol",98]},"MX-5 NB":{"1998–2005":["1.8 petrol",107]},"MX-5 NC":{"2005–2015":["2.0 petrol",118]},"Mazda 3 SP25":{"2009–2018":["2.5 petrol",138]},"Mazda 3 G25 Astina":{"2019–2024":["2.5 petrol",139]},"Mazda 6 MPS":{"2005–2007":["2.3 turbo petrol AWD",190]},"RX-7 Series 6–8":{"1992–2002":["1.3 twin-turbo rotary petrol",206]},"RX-8":{"2003–2012":["1.3 rotary petrol",170]},"BT-50 3.0":{"2021–2024":["3.0 turbo diesel",140]}
  },
  Mercedes:{
    "A250 Sport":{"2013–2018":["2.0 turbo petrol",155]},"AMG A35":{"2019–2024":["2.0 turbo petrol",225]},"AMG A45 S":{"2020–2024":["2.0 turbo petrol",310]},"C250":{"2011–2015":["1.8 turbo petrol",150]},"C43 AMG":{"2016–2024":["3.0 V6 twin-turbo petrol",270]},"C63 AMG":{"2008–2014":["6.2 V8 petrol",336],"2015–2021":["4.0 V8 twin-turbo petrol",375]},"E63 AMG":{"2010–2016":["5.5 V8 twin-turbo petrol",430],"2017–2023":["4.0 V8 twin-turbo petrol",450]},"CLA45 AMG":{"2014–2019":["2.0 turbo petrol",280],"2020–2024":["2.0 turbo petrol",310]}
  },
  Mitsubishi:{
    "Lancer Evolution VI":{"1999–2001":["2.0 turbo petrol AWD",206]},"Lancer Evolution VII–IX":{"2001–2007":["2.0 turbo petrol AWD",206]},"Lancer Ralliart":{"2008–2015":["2.0 turbo petrol AWD",177]},"Pajero 3.2 Di-D":{"2007–2021":["3.2 turbo diesel",141]},"Pajero Sport":{"2015–2024":["2.4 turbo diesel",133]},"Triton 4M41":{"2006–2014":["3.2 turbo diesel",118]},"Triton 4N15":{"2015–2023":["2.4 turbo diesel",133]},"ASX 2.4":{"2015–2022":["2.4 petrol",123]}
  },
  Nissan:{
    "Skyline GT-R R32":{"1989–1994":["2.6 twin-turbo petrol AWD",206]},"Skyline GT-R R33":{"1995–1998":["2.6 twin-turbo petrol AWD",206]},"Skyline GT-R R34":{"1999–2002":["2.6 twin-turbo petrol AWD",206]},"Skyline 200SX S15":{"1999–2002":["2.0 turbo petrol",147]},
    "350Z":{"2003–2009":["3.5 V6 petrol",230]},"Z":{"2022–2024":["3.0 V6 twin-turbo petrol",298]},"Patrol GU TD42":{"1997–2007":["4.2 turbo diesel",114]},"Patrol GU ZD30":{"2000–2016":["3.0 turbo diesel",118]},"Patrol Y62":{"2013–2024":["5.6 V8 petrol",298]},"Navara D40":{"2005–2015":["2.5 turbo diesel",140]},"Navara Pro-4X Warrior":{"2021–2024":["2.3 twin-turbo diesel",140]},"Pulsar SSS N15":{"1995–2000":["2.0 petrol",105]}
  },
  Subaru:{
    "WRX GC8":{"1994–2000":["2.0 turbo petrol AWD",155]},"WRX GD":{"2001–2007":["2.0/2.5 turbo petrol AWD",169]},"WRX GR/GV":{"2008–2014":["2.5 turbo petrol AWD",195]},"WRX VB":{"2022–2024":["2.4 turbo petrol AWD",202]},
    "WRX STI GC8":{"1999–2000":["2.0 turbo petrol AWD",206]},"WRX STI GD":{"2001–2007":["2.0/2.5 turbo petrol AWD",206]},"WRX STI GR/GV":{"2008–2014":["2.5 turbo petrol AWD",221]},"WRX STI VA":{"2015–2021":["2.5 turbo petrol AWD",221]},
    "BRZ ZC6":{"2012–2020":["2.0 petrol",147]},"BRZ ZD8":{"2022–2024":["2.4 petrol",174]},"Liberty GT":{"2004–2009":["2.0/2.5 turbo petrol AWD",195]},"Forester XT":{"2003–2008":["2.5 turbo petrol AWD",169],"2009–2018":["2.0/2.5 turbo petrol AWD",177]}
  },
  Suzuki:{
    "Swift Sport ZC31S":{"2006–2011":["1.6 petrol",92]},"Swift Sport ZC32S":{"2012–2017":["1.6 petrol",100]},"Swift Sport ZC33S":{"2018–2024":["1.4 turbo petrol",103]},"Jimny":{"2019–2024":["1.5 petrol",75]},"Vitara Turbo":{"2016–2024":["1.4 turbo petrol",103]}
  },
  Toyota:{
    "86 GT/GTS":{"2012–2021":["2.0 petrol",147]},"GR86":{"2022–2024":["2.4 petrol",174]},"Supra JZA80":{"1993–2002":["3.0 twin-turbo petrol",206]},"Supra JZA70":{"1986–1992":["3.0 turbo petrol",173]},"MR2 SW20":{"1990–1999":["2.0 turbo petrol",180]},
    "Corolla Sportivo":{"2003–2005":["1.8 petrol",141]},"Corolla GR":{"2023–2024":["1.6 turbo petrol AWD",221]},"Celica GT-Four ST205":{"1994–1999":["2.0 turbo petrol AWD",178]},"Caldina GT-Four":{"1997–2007":["2.0 turbo petrol AWD",191]},
    "LandCruiser 70 V8":{"2007–2024":["4.5 V8 turbo diesel",151]},"LandCruiser 300":{"2021–2024":["3.3 V6 twin-turbo diesel",227]},"Hilux 2.8":{"2015–2024":["2.8 turbo diesel",150]},"Hilux GR Sport":{"2023–2024":["2.8 turbo diesel",165]},"Camry V6":{"2012–2023":["3.5 V6 petrol",224]}
  },
  Volkswagen:{
    "Golf 110TSI Mk7":{"2013–2020":["1.4 TSI turbo petrol",110]},"Golf GTI Performance":{"2014–2020":["2.0 TSI turbo petrol",180]},"Golf R Wagon":{"2015–2024":["2.0 TSI turbo petrol",235]},"Polo GTI 9N3":{"2006–2009":["1.8 turbo petrol",110]},"Passat R36":{"2008–2010":["3.6 VR6 petrol AWD",220]},"Arteon R":{"2022–2024":["2.0 TSI turbo petrol",235]},"Tiguan 162TSI":{"2017–2024":["2.0 TSI turbo petrol",162]},"Amarok 2.0 BiTDI":{"2011–2022":["2.0 twin-turbo diesel",132]}
  },
  Volvo:{
    "S60 T6 Polestar":{"2014–2016":["3.0 turbo petrol",257]},"S60 Polestar":{"2017–2018":["2.0 turbo/supercharged petrol",270]},"V60 Polestar":{"2014–2018":["2.0 turbo/supercharged petrol",270]},"XC60 T6":{"2018–2024":["2.0 turbo/supercharged petrol",235]},"XC90 T8":{"2016–2024":["2.0 turbo/supercharged hybrid",300]}
  }
};
Object.entries(expandedVehicles).forEach(([makeName,models])=>{vehicles[makeName]=vehicles[makeName]||{};Object.assign(vehicles[makeName],models)});
const legacyHoldenRecords=Object.fromEntries(replacedHoldenModels.map(m=>[m,{...vehicles.Holden[m]}]));
function restoreLegacyVehicle(mk,mo,yr){if(mk==='Holden'&&!vehicles[mk]?.[mo]?.[yr]&&legacyHoldenRecords[mo]?.[yr])vehicles[mk][mo][yr]=legacyHoldenRecords[mo][yr];}
applyVehicleCatalogue(vehicles);
const $=id=>document.getElementById(id), make=$('make'),model=$('model'),year=$('year'),engine=$('engine');
if($('vehicleCount'))$('vehicleCount').textContent=Object.values(vehicles).reduce((n,models)=>n+Object.values(models).reduce((sum,years)=>sum+Object.keys(years).length,0),0)+'+';
Object.keys(vehicles).sort().forEach(x=>make.add(new Option(x,x)));
const regoLinks={VIC:'https://service.vic.gov.au/find-services/transport-and-driving/registration/check-registration/vehicle',NSW:'https://check-registration.service.nsw.gov.au/',QLD:'https://www.service.transport.qld.gov.au/checkrego/public/Welcome.xhtml',SA:'https://account.ezyreg.sa.gov.au/account/check-registration.htm',WA:'https://online.transport.wa.gov.au/webExternal/registration/',TAS:'https://www.transport.tas.gov.au/vehicles_and_vehicle_inspections/registration/registration_check',ACT:'https://rego.act.gov.au/regosoawicket/public/reg/FindRegistrationPage',NT:'https://nt.gov.au/driving/rego/check,-renew-or-transfer-your-registration/check-your-registration'};
document.querySelectorAll('.finder-tab').forEach(tab=>tab.onclick=()=>{document.querySelectorAll('.finder-tab').forEach(x=>{x.classList.toggle('active',x===tab);x.setAttribute('aria-selected',String(x===tab))});const manual=tab.dataset.finderTab==='manual';$('regoPanel').classList.toggle('hidden',manual);$('manualPanel').classList.toggle('hidden',!manual);if(manual)make.focus();else $('regoNumber').focus()});
$('regoNumber').addEventListener('input',e=>{e.target.value=e.target.value.toUpperCase().replace(/[^A-Z0-9]/g,'')});
$('regoNumber').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();$('regoLookup').click()}});
$('regoLookup').onclick=()=>{const plate=$('regoNumber').value.trim(),state=$('regoState').value;if(!plate){$('regoStatus').textContent='Enter your registration number first.';$('regoNumber').focus();return}$('regoStatus').textContent=`Official ${state} rego check opened. Use the confirmed make and model in ShopTheBuild when you return.`;window.open(regoLinks[state],'_blank','noopener');document.querySelector('[data-finder-tab="manual"]').click()};
function reset(el,label){el.innerHTML=`<option value="">${label}</option>`;el.disabled=true}
make.onchange=()=>{reset(model,'Select model');reset(year,'Year');reset(engine,'Engine');if(!make.value)return;Object.keys(vehicles[make.value]).sort().forEach(x=>model.add(new Option(x,x)));model.disabled=false};
model.onchange=()=>{reset(year,'Year');reset(engine,'Engine');if(!model.value)return;Object.keys(vehicles[make.value][model.value]).sort((a,b)=>(+b.match(/\d{4}/)?.[0]||0)-(+a.match(/\d{4}/)?.[0]||0)).forEach(x=>year.add(new Option(x,x)));year.disabled=false};
year.onchange=()=>{reset(engine,'Engine');if(!year.value)return;const d=vehicles[make.value][model.value][year.value];engine.add(new Option(d[0],d[0]));engine.disabled=false};
function profile(name){let type=/diesel/i.test(name)?'diesel':/turbo|supercharged/i.test(name)?'turbo':'na';return type}
function modsFor(type){
 const common=[
  {s:'support',n:'Performance tyres',d:'A set of four quality road-performance tyres, balanced and fitted.',g:'Control gain',parts:'$900–$1,500',fitted:'$1,050–$1,750',q:'performance tyres'},
  {s:'support',n:'Street brake package',d:'Quality street pads, high-temperature fluid and labour. Rotors cost extra if needed.',g:'Stopping confidence',parts:'$400–$700',fitted:'$650–$1,000',q:'performance brake pads and fluid'},
  {s:'support',n:'Suspension setup',d:'Matched springs or entry-level coilovers, installation and a wheel alignment.',g:'Handling gain',parts:'$1,300–$2,500',fitted:'$2,000–$3,600',q:'performance suspension coilovers'},
  {s:'support',n:'Engine mounts',d:'Fresh or uprated mounts reduce drivetrain movement and sharpen shifts, with some extra vibration possible.',g:'Sharper response',parts:'$500–$900',fitted:'$850–$1,400',q:'performance engine mounts'},
  {s:'support',n:'Limited-slip differential',d:'Helps put power down through both driven wheels instead of spinning the unloaded wheel.',g:'Traction gain',parts:'$2,000–$3,000',fitted:'$3,600–$5,000',q:'limited slip differential LSD'},
  {s:'support',n:'Chassis bracing',d:'Quality sway bars or bracing can reduce body roll and improve steering response.',g:'Handling balance',parts:'$700–$1,400',fitted:'$1,000–$2,000',q:'sway bar chassis brace'},
  {s:'support',n:'Oil cooling upgrade',d:'Helps control oil temperature during track use, towing or repeated high-load driving.',g:'Heat control',parts:'$850–$1,500',fitted:'$1,300–$2,100',q:'performance oil cooler kit'}];
 const turbo=[
  {s:'1',n:'ECU calibration',d:'A custom or reputable off-the-shelf tune matched to Australian premium fuel.',g:'+10–25%',parts:'$1,000–$1,400',fitted:'$1,300–$1,800',q:'ECU dyno tune'},
  {s:'1',n:'High-flow intake',d:'Improves induction sound and may reduce restriction; gains alone are usually modest.',g:'0–5%',parts:'$600–$1,100',fitted:'$750–$1,350',q:'performance cold air intake'},
  {s:'1',n:'Turbo inlet pipe',d:'Replaces restrictive intake plumbing ahead of the turbo and complements an intake and tune.',g:'Response gain',parts:'$350–$700',fitted:'$550–$900',q:'turbo inlet pipe'},
  {s:'1',n:'Colder spark plugs',d:'Correctly gapped plugs help prevent misfire when cylinder pressure rises after tuning.',g:'Reliability',parts:'$150–$250',fitted:'$300–$500',q:'performance spark plugs'},
  {s:'1',n:'Turbo muffler delete',d:'Can sharpen turbo sound and smooth a small section of the outlet path; power gain is minor.',g:'Sound / response',parts:'$150–$300',fitted:'$300–$500',q:'turbo muffler delete'},
  {s:'2',n:'Upgraded intercooler',d:'Controls intake temperature so performance stays consistent under repeated load.',g:'Consistency',parts:'$1,200–$1,900',fitted:'$1,700–$2,600',q:'performance intercooler kit'},
  {s:'2',n:'Compliant cat-back exhaust',d:'Adds sound and may improve flow while retaining factory emissions equipment.',g:'0–5%',parts:'$1,500–$2,600',fitted:'$1,900–$3,200',q:'cat back exhaust system'},
  {s:'2',n:'Charge pipes',d:'Stronger, smoother charge plumbing can improve durability at higher boost levels.',g:'Boost reliability',parts:'$450–$800',fitted:'$750–$1,200',q:'performance turbo charge pipe kit'},
  {s:'2',n:'High-flow downpipe',d:'Can reduce exhaust restriction but may require engineering approval and must remain emissions compliant.',g:'+3–10%',parts:'$1,000–$1,700',fitted:'$1,400–$2,300',q:'high flow catted downpipe'},
  {s:'2',n:'Fuel system upgrade',d:'An upgraded pump or injectors may be required for ethanol blends or higher boost targets.',g:'Power headroom',parts:'$1,100–$2,200',fitted:'$1,700–$3,000',q:'performance fuel pump injector kit'},
  {s:'2',n:'TCU or gearbox tune',d:'Raises torque limits and optimises shift behaviour on supported automatic and dual-clutch gearboxes.',g:'Faster shifts',parts:'$900–$1,300',fitted:'$1,050–$1,550',q:'TCU gearbox tune'},
  {s:'2',n:'Upgraded turbo',d:'A larger or hybrid turbo can deliver a major gain but needs matching fuel, cooling and calibration.',g:'+25–60% potential',parts:'$4,000–$6,500',fitted:'$6,500–$9,500',q:'hybrid performance turbo kit'}];
 const diesel=[
  {s:'1',n:'Conservative ECU tune',d:'Can improve torque and response when calibrated around safe exhaust temperatures.',g:'+10–20%',parts:'$1,100–$1,500',fitted:'$1,450–$1,950',q:'diesel ECU dyno tune'},
  {s:'1',n:'Transmission tune',d:'Optimised shift strategy can better use added torque where supported.',g:'Driveability',parts:'$850–$1,150',fitted:'$1,000–$1,400',q:'transmission TCU tune'},
  {s:'1',n:'High-flow panel filter',d:'A quality replacement filter can reduce restriction without exposing the engine to excess dust.',g:'Small response gain',parts:'$130–$220',fitted:'$170–$280',q:'diesel high flow panel filter'},
  {s:'1',n:'Throttle controller',d:'Changes pedal sensitivity for quicker response but does not create extra engine power.',g:'Sharper pedal',parts:'$300–$400',fitted:'$400–$550',q:'diesel throttle controller'},
  {s:'1',n:'Catch can',d:'A properly designed sealed catch can may reduce oil vapour entering the intake system.',g:'Intake protection',parts:'$500–$750',fitted:'$800–$1,100',q:'diesel catch can kit'},
  {s:'2',n:'Upgraded intercooler',d:'Helps manage charge temperature when towing or working the engine hard.',g:'Consistency',parts:'$1,200–$1,900',fitted:'$1,700–$2,600',q:'diesel performance intercooler kit'},
  {s:'2',n:'Compliant exhaust',d:'A legal exhaust may reduce restriction while retaining the DPF, catalysts and other emissions equipment.',g:'Flow / sound',parts:'$1,600–$2,500',fitted:'$2,100–$3,300',q:'DPF back diesel exhaust system'},
  {s:'2',n:'Upgraded intake or snorkel',d:'A sealed high-flow system can support tuned airflow while keeping water and dust management in mind.',g:'Airflow support',parts:'$900–$1,500',fitted:'$1,300–$2,100',q:'high flow diesel airbox snorkel'},
  {s:'2',n:'Fuel system upgrade',d:'Higher-output injectors or pump components may be needed for larger power targets.',g:'Power headroom',parts:'$2,500–$4,200',fitted:'$3,800–$5,800',q:'diesel performance injectors fuel pump'},
  {s:'2',n:'Upgraded turbo',d:'A larger or high-flow turbo can add substantial torque but needs careful EGT and boost control.',g:'+20–45% potential',parts:'$3,500–$5,500',fitted:'$6,000–$8,200',q:'diesel upgraded turbo kit'},
  {s:'support',n:'EGT monitoring',d:'Useful feedback for tuned tow vehicles; keep all emissions equipment intact.',g:'Engine protection',parts:'$350–$550',fitted:'$650–$900',q:'exhaust gas temperature gauge kit'},
  {s:'support',n:'Transmission cooler',d:'Adds cooling capacity for towing, sand driving and tuned torque loads.',g:'Gearbox protection',parts:'$650–$1,100',fitted:'$1,050–$1,600',q:'automatic transmission cooler kit'}];
 const na=[
  {s:'1',n:'Panel filter or intake',d:'Adds induction character; expect a small gain unless the factory system is restrictive.',g:'0–3%',parts:'$350–$800',fitted:'$450–$1,000',q:'performance air intake'},
  {s:'1',n:'ECU calibration',d:'Can sharpen throttle and optimise ignition, but naturally aspirated gains are modest.',g:'0–7%',parts:'$1,000–$1,400',fitted:'$1,250–$1,700',q:'naturally aspirated ECU dyno tune'},
  {s:'1',n:'Cat-back exhaust',d:'A compliant system can add sound and reduce some restriction while retaining emissions equipment.',g:'0–4%',parts:'$1,400–$2,500',fitted:'$1,800–$3,100',q:'cat back performance exhaust'},
  {s:'1',n:'Lightweight crank pulley',d:'Reduces rotating mass for slightly sharper response when the design retains safe harmonic control.',g:'Sharper response',parts:'$400–$650',fitted:'$700–$1,000',q:'lightweight crank pulley'},
  {s:'1',n:'Throttle body upgrade',d:'Can support airflow on some engines, especially when paired with intake and calibration changes.',g:'0–3%',parts:'$650–$1,050',fitted:'$950–$1,450',q:'performance throttle body'},
  {s:'2',n:'Headers & exhaust',d:'A matched, compliant system may improve flow. Check noise and emissions approval first.',g:'+3–8%',parts:'$3,000–$4,500',fitted:'$4,200–$6,000',q:'headers performance exhaust'},
  {s:'2',n:'Intake manifold',d:'A tuned-length or higher-flow manifold can shift and improve the useful power band.',g:'+2–8%',parts:'$1,400–$2,400',fitted:'$2,200–$3,500',q:'performance intake manifold'},
  {s:'2',n:'Performance camshafts',d:'More aggressive cam profiles can add top-end power but may affect idle and emissions compliance.',g:'+5–15%',parts:'$2,000–$3,500',fitted:'$4,500–$6,500',q:'performance camshaft kit'},
  {s:'2',n:'High-compression package',d:'Pistons and supporting machine work can lift naturally aspirated output but require a full custom tune.',g:'+8–20%',parts:'$4,500–$7,000',fitted:'$9,000–$13,000',q:'high compression piston kit'},
  {s:'2',n:'Supercharger or turbo kit',d:'Forced induction delivers the largest gain but requires fuel, cooling, drivetrain and engineering upgrades.',g:'+30–70% potential',parts:'$8,500–$13,000',fitted:'$14,000–$21,000',q:'supercharger turbo conversion kit'},
  {s:'support',n:'Shorter final drive',d:'Does not add power, but can improve acceleration at the cost of higher cruising rpm.',g:'Faster response',parts:'$2,000–$3,000',fitted:'$4,000–$5,500',q:'short final drive differential gears'}];
 const generic=[
  {s:'support',cat:'paint',generic:true,n:'Vehicle wrap',d:'A colour-change or partial wrap. Generic guide only — not a checked film kit for this body. Confirm fitment before ordering.',g:'Appearance',parts:'Quote required',fitted:'Quote required',q:'vehicle vinyl wrap'}
 ];
 return (type==='turbo'?turbo:type==='diesel'?diesel:na).concat(common).concat(generic)
}
function yearSpan(key){const nums=String(key||'').match(/\d{4}/g);if(!nums)return null;const start=+nums[0];const open=nums.length===1&&/[–—-]\s*$/.test(String(key));const end=nums[1]?+nums[1]:(open?9999:start);return {start:Math.min(start,end),end:Math.max(start,end)}}
function spansOverlap(span,from,to){return !!span&&span.start<=to&&span.end>=from}
function seriesBlob(){return `${model.value} ${year.value}`.toLowerCase()}
function mentions(re){return re.test(seriesBlob())}
function listedParts(){
 const match=window.__shopMatch;
 if(!match || !match.buildYear || match.range!==year.value || match.make!==make.value || match.model!==model.value) return [];
 const engine=(vehicles[make.value]&&vehicles[make.value][model.value]&&vehicles[make.value][model.value][year.value]||[''])[0]||'';
 const e=engine.toLowerCase();
 const span={start:match.buildYear,end:match.buildYear};
 const holden=make.value==='Holden'||make.value==='HSV';
 const commodore=holden&&/commodore|clubsport|maloo|gts|senator|grange|ute ss|crewman/.test(seriesBlob());
 const v8=/v8/.test(e);
 const holden308=commodore&&/5\.0|4\.9|4\.2|304|308/.test(e)&&!/ls1|ls2|ls3/.test(e)&&spansOverlap(span,1978,1999);
 const lsFamily=commodore&&(/ls1|ls2|ls3/.test(e)||(/ve|vf|vx|vy|vz/.test(seriesBlob())&&/6\.0|6\.2/.test(e)&&!/supercharged/.test(e)))&&spansOverlap(span,1999,2017);
 const vnvs=commodore&&(/vn|vp|vr|vs/.test(seriesBlob())||(spansOverlap(span,1988,1997)&&!/vt|vx|vy|vz|ve|vf/.test(seriesBlob())))&&/v6|v8/.test(e);
 const vlvs=commodore&&(/vl|vn|vp|vr|vs/.test(seriesBlob())||(spansOverlap(span,1986,1997)&&!/vt|vx|vy|vz|ve|vf|vb|vh|vk/.test(seriesBlob())));
 const vtvz=commodore&&(/vt|vx|vy|vz|vu/.test(seriesBlob())||(spansOverlap(span,1997,2006)&&!/ve|vf|vn|vp|vr|vs/.test(seriesBlob())));
 const throughVf=commodore&&spansOverlap(span,1978,2017)&&!/zb|2018|2019|2020/.test(seriesBlob());
 const vevfV8=commodore&&v8&&/ve|vf|gen-f|r8 ve/.test(seriesBlob())&&!/v6/.test(e)&&spansOverlap(span,2006,2017);
 const fit=' Confirm fitment before ordering.';
 const asof='Listed price when checked 7 Dec 2026';
 const parts=[];
 if(holden308){
  parts.push({s:'2',cat:'engine-build',curated:true,n:'Holden 355 HP2 Performance Stroker Rotating Assembly Kit',supplier:'Port City Engines',supplierUrl:'https://pcengines.com.au/product/holden-355-hp2-performance-stroker-rotating-assembly-kit/',d:'Scat rotating assembly listed for Holden 304/308: Commodore VB–VL 308 (1978–86), VN–VS Series I 5.0 (1988–97) and VS II–VT 5.0 (1997–99). Not for 5.7 or LS engines.'+fit,g:'Stroker assembly',parts:'$4,067.90–$4,716.90',fitted:'Quote required',priceNote:asof,q:'Holden 355 stroker rotating assembly',retailQuery:'Holden 355 stroker'});
  parts.push({s:'2',cat:'engine-build',curated:true,n:'Holden V8 stroker kits (304/308)',supplier:'Performance Wholesale',supplierUrl:'https://performancewholesale.com.au/pages/stroker-kits-holden-v8-engine',d:'Holden 304/308 stroker kits. The supplier page does not publish a single price.'+fit,g:'Stroker kit',parts:'Quote required',fitted:'Quote required',priceNote:asof,q:'Holden 304 308 stroker kit',retailQuery:'Holden 308 stroker'});
 }
 if(lsFamily){
  parts.push({s:'2',cat:'engine-build',curated:true,n:'LS stroker kits',supplier:'Performance Wholesale',supplierUrl:'https://performancewholesale.com.au/pages/stroker-kits-holden-chev-ls-engine',d:'LS stroker kits listed for LS1/LS2/LS3 Commodores VT–VF. The supplier page does not publish a single price.'+fit,g:'Stroker kit',parts:'Quote required',fitted:'Quote required',priceNote:asof,q:'LS stroker kit Commodore',retailQuery:'LS stroker kit'});
 }
 if(vnvs){
  parts.push({s:'support',cat:'driveline',curated:true,n:'RTS Spicer 4.11:1 ring and pinion',supplier:'RTS',supplierUrl:'https://www.rts.com.au/rts-m78-differential-gear-ring-and-pinion-4.11-1-f',d:'BorgWarner M75/M76/M78 ring and pinion for Commodore VN–VS V6/V8. Ute M78 pinion differs — confirm the centre before ordering.'+fit,g:'4.11 ratio',parts:'$546',fitted:'Quote required',priceNote:asof,q:'RTS 4.11 BorgWarner differential gear',retailQuery:'Spicer 4.11 ratio'});
 }
 if(vlvs){
  parts.push({s:'support',cat:'driveline',curated:true,n:'Dana Spicer 4.1 diff gears',supplier:'The Diff Shoppe',supplierUrl:'https://thediffshoppe.com.au/index.php/product/commodore-4-1-diff-gears/',d:'Listed for VL–VS BorgWarner Commodore differentials.'+fit,g:'4.1 ratio',parts:'$489',fitted:'Quote required',priceNote:asof,q:'Commodore 4.1 diff gears',retailQuery:'Commodore 4.1 diff gears'});
 }
 if(vtvz){
  parts.push({s:'2',cat:'transmission',curated:true,n:'TR6060/T56 conversion shifter full kit',supplier:'Malex Motorsports',supplierUrl:'https://malexmotorsports.com/products/vt-vx-vy-vz-vu-commodore-tr6060-tremec-6-speed-conversion-shifter-kit-full-kit',d:'Shifter kit listed for VT, VX, VY, VZ and VU Commodore. This is the shifter kit, not a complete gearbox.'+fit,g:'6-speed conversion',parts:'$276',fitted:'Quote required',priceNote:asof,q:'Commodore TR6060 T56 shifter kit',retailQuery:'TR6060 shifter'});
 }
 if(throughVf){
  parts.push({s:'2',cat:'transmission',curated:true,n:'Tremec T5/T56/TR6060 gearboxes',supplier:'Mal Wood Automotive',supplierUrl:'https://malwoodauto.com.au/pages/transmissions',d:'Gearboxes listed for VB–VK, VL, VN–VS and VT–VF. The supplier page does not publish a single price.'+fit,g:'Gearbox',parts:'Quote required',fitted:'Quote required',priceNote:asof,q:'Tremec gearbox Commodore',retailQuery:'Tremec TR6060'});
 }
 if(vevfV8){
  parts.push({s:'2',cat:'turbo',curated:true,n:'Harrop TVS2650 supercharger kit',supplier:'Harrop',supplierUrl:'https://www.harrop.com.au/tvs2650-holden-ve-vf-commodore',dealerUrl:'https://www.harrop.com.au/dealers/',d:'Supply-only kit listed for VE/VF V8, including HSV LS2/LS3. Fitted price is via Harrop dealers.'+fit,g:'Supercharger',parts:'$16,500',fitted:'Fitted price via Harrop dealers',priceNote:asof+' · supply only',q:'Harrop TVS2650 Commodore supercharger',retailQuery:'Harrop TVS2650'});
 }
 parts.push(
  {s:'support',cat:'paint',curated:true,n:'Respray quotes · AutoGuru',supplier:'AutoGuru',supplierUrl:'https://www.autoguru.com.au/repairs/vehicle-respray',d:'Request respray quotes. No price is listed here.'+fit,g:'Get quotes',parts:'Get quotes',fitted:'Get quotes',priceNote:'No listed price',q:'car respray quote'},
  {s:'support',cat:'paint',curated:true,n:'Respray quotes · Airtasker',supplier:'Airtasker',supplierUrl:'https://www.airtasker.com/au/services/car-respray/',d:'Request respray quotes. No price is listed here.'+fit,g:'Get quotes',parts:'Get quotes',fitted:'Get quotes',priceNote:'No listed price',q:'car respray quote'}
 );
 if(!parts.some(p=>p.cat==='transmission')){
  parts.push({s:'2',cat:'transmission',generic:true,n:'Manual gearbox conversion',d:'A manual gearbox swap, including clutch and shifter. Generic guide only — not a checked kit or part number for this car. Confirm fitment before ordering.',g:'Driver control',parts:'Quote required',fitted:'Quote required',q:'manual gearbox conversion kit'});
 }
 return parts.map(part=>({...part,generic:true}));
}
function searchLinks(m){
 const car=m.genericSearch?'':`${year.value} ${make.value} ${model.value} `;
 const q=`${car}${m.q}`.trim();
 return {shop:`https://www.ebay.com.au/sch/i.html?_nkw=${encodeURIComponent(q)}`,installer:`https://www.google.com/maps/search/${encodeURIComponent(`${m.q} installer near me`)}`}
}
function factoryHp(){
 const d=vehicles[make.value]?.[model.value]?.[year.value];
 return d && !d[2]?.identityOnly && Number.isFinite(d[1]) ? d[1]*1.34102 : 0;
}
function hpGain(m){if(!factoryHp())return 'Exact engine required';const pct=m.g.match(/(\d+)–(\d+)%/);if(!pct)return 'No direct HP gain';const low=Math.round(factoryHp()*Number(pct[1])/100),high=Math.round(factoryHp()*Number(pct[2])/100);return low===0?`Up to +${high} hp`:`+${low}–${high} hp`}
const stateRules={VIC:'Check VicRoads VSB 14. Exhaust, emissions, ride height, engine and power changes may require a VASS engineer.',NSW:'Check Transport for NSW VSI 6. Significant powertrain, emissions, suspension and brake changes may need certification.',QLD:'Check Queensland Code of Practice and LS modification codes. Some changes require an Approved Person certificate.',SA:'Check SA vehicle standards. Major engine, induction, exhaust and suspension changes may need approval before fitting.',WA:'Check WA Department of Transport modification guidance. Obtain approval for major performance or structural changes.',TAS:'Check Transport Tasmania modification requirements. Engineering approval may apply to significant changes.',ACT:'Check Access Canberra modified vehicle rules and the national modification code before major changes.',NT:'Check NT modified vehicle standards and arrange inspection or certification where required.'};
const selectedMods=new Set();
let currentMods=[],currentType='',activeStage='all',currentVehicle='';
const CONFIGURED_KEY='shopthebuild-configured-parts';
function loadConfigured(){try{const raw=JSON.parse(localStorage.getItem(CONFIGURED_KEY)||'[]');return Array.isArray(raw)?raw:[]}catch(e){return []}}
let configuredParts=loadConfigured();
function saveConfigured(){localStorage.setItem(CONFIGURED_KEY,JSON.stringify(configuredParts))}
window.shopConfiguredParts=function(){return configuredParts.slice()};
window.shopAddConfiguredPart=function(part){
 const entry={s:'support',cat:'holley-custom',placeholder:true,generic:true,genericSearch:true,n:part.name,d:part.description,g:'Configuration',parts:'See supplier',fitted:'See supplier',q:part.query||'carburettor'};
 if(configuredParts.some(item=>item.n===entry.n))return {ok:false,reason:'already'};
 configuredParts.push(entry);saveConfigured();
 if(currentVehicle && currentMods.length){if(!currentMods.some(item=>item.n===entry.n))currentMods.push(entry);selectedMods.add(entry.n);renderMods();renderBuild()}
 return {ok:true,inPlanner:!!currentVehicle && currentMods.length>0};
};
window.shopRemoveConfiguredPart=function(name){
 configuredParts=configuredParts.filter(item=>item.n!==name);saveConfigured();selectedMods.delete(name);currentMods=currentMods.filter(item=>item.n!==name);
 if(currentVehicle){renderMods();renderBuild()}
};
function moneyNums(value){const nums=String(value||'').match(/\d+(?:,\d{3})*(?:\.\d+)?/g);if(!nums)return null;const parsed=nums.map(x=>Number(x.replace(/,/g,''))).filter(n=>Number.isFinite(n));if(!parsed.length)return null;return parsed.length===1?[parsed[0],parsed[0]]:[parsed[0],parsed[parsed.length-1]]}
function moneyMid(value){const nums=moneyNums(value);return nums?Math.round((nums[0]+nums[1])/2):0}
function moneyHigh(value){const nums=moneyNums(value);return nums?nums[1]:0}
function money(value){return new Intl.NumberFormat('en-AU',{style:'currency',currency:'AUD',maximumFractionDigits:0}).format(value)}
function vehicleKey(){
 const match=window.__shopMatch;
 const period=match?.buildYear || year.value;
 return `${period} ${make.value} ${model.value}`;
}
function buildSnapshot(){
 return {make:make.value,model:model.value,year:year.value,buildYear:window.__shopMatch?.buildYear,
         body:window.__shopMatch?.body,mods:currentMods.filter(m=>selectedMods.has(m.n)).map(m=>m.n)};
}
function estimate(mods,field){
 const amounts=mods.map(m=>moneyNums(m[field]));
 const known=amounts.filter(Boolean);
 const total=known.reduce((sum,[low,high])=>sum+Math.round((low+high)/2),0);
 if(known.length===amounts.length)return money(total);
 return known.length?money(total)+' + quotes':'Quote required';
}
function vehicleAdvice(type){
 const family=make.value==='Audi'||make.value==='Volkswagen'?'VAG':make.value==='Holden'||make.value==='HSV'?'Holden/HSV':make.value==='Honda'?'Honda':make.value;
 const notes={VAG:'Prioritise a diagnostic scan, DSG/Haldex servicing where fitted, cooling and a tune written for the exact ECU and fuel.', 'Holden/HSV':'Start with engine and transmission health, then match intake, exhaust and calibration. V8 driveline and brake condition matter as torque rises.',Honda:'Naturally aspirated Hondas respond best to a matched intake, header, exhaust and tune; turbo models need temperature control before more boost.',Jeep:'Check cooling, transmission service history and driveline condition before adding torque, especially for towing.',Ford:'Confirm fuel system, cooling and transmission capacity before chasing larger gains.',Toyota:'Confirm the engine family and the chassis generation before choosing parts. Turbo cars need cooling and fuel checks before a larger tune.',Nissan:'Confirm whether the car is turbo, naturally aspirated or a diesel four-wheel drive. Cooling and drivetrain limits come before more torque.',Mazda:'Confirm the generation and whether the engine is a piston engine or a rotary. Rotaries need specialist service before performance parts.',Subaru:'Confirm the chassis generation and whether the car is turbo and all-wheel drive. Tyres, brakes and cooling come before a larger tune.',Mitsubishi:'Confirm whether the car is an Evolution or a diesel ute or four-wheel drive. Heat and drivetrain capacity come before more torque.'};
 return `<strong>${family}-specific starting point:</strong> ${notes[family]||`Use a specialist familiar with the ${vehicles[make.value][model.value][year.value][0]} powertrain and confirm its service history before tuning.`} <span>${type==='na'?'Expect smaller engine gains; tyres, gearing and response upgrades can offer better value.':'Heat management and conservative calibration should come before peak dyno numbers.'}</span>`
}
function visibleMods(){const budget=Number($('budget').value);return currentMods.filter(m=>(activeStage==='all'||m.s===activeStage)&&(budget===999999 || (moneyNums(m.fitted) && moneyHigh(m.fitted)<budget)))}
const premiumBrands={
 tune:[['APR','https://www.goapr.com/'],['Unitronic','https://www.getunitronic.com/'],['COBB Tuning','https://www.cobbtuning.com/'],['EcuTek','https://www.ecutek.com/'],['Haltech','https://www.haltech.com/'],['MoTeC','https://www.motec.com.au/'],['Hondata','https://www.hondata.com/']],
 intake:[['Eventuri','https://www.eventuri.net/'],['RacingLine','https://www.racingline.com/'],['Forge Motorsport','https://www.forgemotorsport.com/'],['aFe POWER','https://afepower.com/'],['K&N','https://www.knfilters.com/'],['HKS','https://www.hks-power.co.jp/en/']],
 exhaust:[['Akrapovič','https://www.akrapovic.com/'],['Milltek Sport','https://www.millteksport.com/'],['AWE','https://awe-tuning.com/'],['Borla','https://www.borla.com/'],['REMUS','https://remus.eu/']],
 turbo:[['Garrett','https://www.garrettmotion.com/racing-and-performance/'],['BorgWarner','https://www.borgwarner.com/aftermarket/boosting-technologies/performance-turbochargers'],['Precision Turbo','https://www.precisionturbo.net/'],['HKS','https://www.hks-power.co.jp/en/']],
 cooling:[['CSF','https://csfrace.com/'],['Wagner Tuning','https://www.wagner-tuning.com/'],['Mishimoto','https://www.mishimoto.com/'],['PWR','https://pwr.com.au/']],
 brakes:[['Brembo','https://www.brembo.com/'],['AP Racing','https://apracing.com/'],['ENDLESS','https://www.endless-brake.info/'],['DBA','https://dba.com.au/']],
 suspension:[['KW Suspensions','https://www.kwsuspensions.com/'],['Öhlins','https://www.ohlins.com/en-us/automotive'],['Bilstein','https://www.bilstein.com/'],['TEIN','https://www.tein.co.jp/e/']],
 fuel:[['Radium Engineering','https://www.radiumauto.com/'],['Injector Dynamics','https://www.t1racedevelopment.com/product-category/injector-dynamics/'],['DeatschWerks','https://deatschwerks.com/'],['Bosch Motorsport','https://www.bosch-motorsport.com/']],
 wheels:[['BBS','https://www.bbs.com/en/'],['HRE','https://www.hrewheels.com/'],['RAYS / VOLK Racing','https://www.rayswheels.co.jp/en/'],['WORK','https://www.workwheelsusa.com/']],
 clutch:[['EXEDY','https://exedy.com.au/'],['OS Giken','https://www.osgiken.co.jp/'],['Sachs Performance','https://www.sachsperformance.com/']],
 cams:[['Kelford Cams','https://kelfordcams.com/'],['TOMEI','https://www.tomei-p.co.jp/'],['Brian Crower','https://www.briancrower.com/']],
 internals:[['CP-Carrillo','https://www.cp-carrillo.com/'],['Wiseco','https://www.wiseco.com/'],['Manley Performance','https://www.manleyperformance.com/']],
 chassis:[['Whiteline','https://whitelineperformance.com/'],['SuperPro','https://superpro.com.au/'],['034Motorsport','https://www.034motorsport.com/']],
 gauges:[['AEM Electronics','https://www.aemelectronics.com/'],['Defi','https://www.defi-shop.com/']],
 tyres:[['Michelin','https://www.michelin.com.au/'],['Pirelli','https://www.pirelli.com/'],['Bridgestone','https://www.bridgestone.com.au/']]
};
const chosenBrands=new Map();
function brandCategory(m){const t=(m.n+' '+m.q).toLowerCase();if(/ecu|tcu|tune|calibration|management/.test(t))return 'tune';if(/turbo|supercharger/.test(t))return 'turbo';if(/intake|inlet|snorkel|airbox|filter/.test(t))return 'intake';if(/exhaust|downpipe|header|muffler/.test(t))return 'exhaust';if(/intercooler|cooler|cooling|radiator/.test(t))return 'cooling';if(/brake/.test(t))return 'brakes';if(/suspension|coilover|spring|damper/.test(t))return 'suspension';if(/fuel|injector|pump/.test(t))return 'fuel';if(/wheel|rim/.test(t))return 'wheels';if(/tyre|tire/.test(t))return 'tyres';if(/clutch|gearbox|transmission|differential|final drive/.test(t))return 'clutch';if(/camshaft|valvetrain/.test(t))return 'cams';if(/piston|compression|engine build/.test(t))return 'internals';if(/mount|brace|sway|chassis|bushing/.test(t))return 'chassis';if(/gauge|monitor|sensor/.test(t))return 'gauges';return ''}
function matchingProducts(m){const match=window.__shopMatch;const identity=match&&match.make===make.value&&match.model===model.value&&match.range===year.value?match:{};const c=window.fitmentForVehicle?window.fitmentForVehicle(make.value,model.value,year.value,identity.buildYear,identity):null;if(!c)return [];const cat=brandCategory(m);return cat==='wheels'?c.wheels||[]:cat==='exhaust'?c.exhausts||[]:(c.performance||[]).filter(p=>p.category===cat);}
function brandOption(m){const products=matchingProducts(m);return `<div class="brand-picker"><label for="brand-${currentMods.indexOf(m)}">Maker-listed product</label><select id="brand-${currentMods.indexOf(m)}" class="brand-select" data-brand-mod="${m.n}" ${products.length?'':'disabled'}><option value="">${products.length?'Choose product':'No checked application yet'}</option>${products.map((p,i)=>`<option value="${i}">${p.brand} · ${p.name}</option>`).join('')}</select><a class="brand-site" target="_blank" rel="noopener" hidden>View maker application ↗</a><small>${products.length?'Confirm exact year, trim and fitment with maker before purchase.':'We have no maker-checked product for this model group. This is an estimated build guide only.'}</small></div>`}

function categoryOf(m){const n=(m.n+' '+(m.q||'')).toLowerCase();if(m.cat)return m.cat;if(/stroker|engine rebuild|engine build/.test(n))return 'engine-build';if(/differential|diff gear|final drive|\blsd\b/.test(n))return 'driveline';if(/gearbox|transmission|manual conversion/.test(n))return 'transmission';if(/respray|\bwrap\b|paint/.test(n))return 'paint';return brandCategory(m)||'other'}
const CATEGORY_ORDER=['engine-build','driveline','transmission','paint','tune','turbo','intake','exhaust','cooling','fuel','brakes','suspension','tyres','wheels','clutch','cams','internals','chassis','gauges','holley-custom','other'];
const CATEGORY_LABEL={'engine-build':'Engine build',driveline:'Driveline',transmission:'Transmission',paint:'Paint and body',tune:'Tuning',turbo:'Forced induction',intake:'Intake',exhaust:'Exhaust',cooling:'Cooling',fuel:'Fuel',brakes:'Brakes',suspension:'Suspension',tyres:'Tyres',wheels:'Wheels',clutch:'Clutch',cams:'Camshafts',internals:'Engine internals',chassis:'Chassis',gauges:'Gauges','holley-custom':'Holley customiser',other:'Other'};
function renderMods(){
 const items=visibleMods().slice().sort((a,b)=>CATEGORY_ORDER.indexOf(categoryOf(a))-CATEGORY_ORDER.indexOf(categoryOf(b))||a.n.localeCompare(b.n));
 let lastCat='';
 $('modsGrid').classList.toggle('mods-grouped',items.length>0);
 $('modsGrid').innerHTML=items.length?items.map((m,i)=>{const links=searchLinks(m),chosen=selectedMods.has(m.n);const cat=categoryOf(m);const head=cat===lastCat?'':(lastCat=cat,`<h3 class="mod-group-title">${CATEGORY_LABEL[cat]||'Other'}</h3>`);return head+`<article class="mod-card ${chosen?'selected':''}" data-stage="${m.s}" data-category="${cat}"><div class="card-top"><span class="tag ${m.s==='support'?'support':''}">${m.s==='support'?'Supporting mod':'Stage '+m.s}</span>${m.generic?'<span class="tag generic">Generic guide — not checked fitment</span>':''}<span class="order-badge">Order ${currentMods.indexOf(m)+1}</span></div><h3>${m.n}</h3><p>${m.d}</p><div class="mod-meta"><div><small>Typical effect</small><strong>${m.g}</strong></div><div class="hp-gain"><small>Estimated gain</small><strong>${hpGain(m)}</strong></div><div><small>Parts only</small><strong>${m.parts}</strong></div><div><small>Typical fitted</small><strong>${m.fitted}</strong></div></div>${brandOption(m)}<button class="add-mod" type="button" data-mod="${m.n}">${chosen?'✓ Added to build':'+ Add to build'}</button>${m.priceNote?`<p class="price-asof">${m.priceNote}. Confirm fitment before ordering.</p>`:''}<div class="mod-links">${m.supplierUrl?`<a class="buy-seller" href="${m.supplierUrl}" target="_blank" rel="noopener">Buy from ${m.supplier||'seller'} <span>↗</span></a>`:''}${m.dealerUrl?`<a href="${m.dealerUrl}" target="_blank" rel="noopener">Harrop dealers <span>↗</span></a>`:''}${(make.value==='Holden'||make.value==='HSV')&&/commodore|clubsport|maloo|gts|senator|grange|crewman/.test(seriesBlob())?`<a href="catalog.html">Checked Commodore parts <span>↗</span></a><span class="affiliate-note">${typeof AFFILIATE_CONFIG!=='undefined'?AFFILIATE_CONFIG.disclosure:'ShopTheBuild may earn a commission from some links.'}</span>`:`<a href="${links.shop}" target="_blank" rel="sponsored noopener" data-affiliate-category="${m.q}">Live product listings <span>↗</span></a>`}<a href="${links.installer}" target="_blank" rel="noopener">Find installer <span>↗</span></a></div></article>`}).join(''):`<p class="no-results">${currentMods.length?'No upgrades fit this budget filter. Increase the budget to see more options.':'Vehicle identified. An exact engine and checked product application are required before we can recommend performance parts.'}</p>`;
 document.querySelectorAll('.brand-select').forEach(sel=>sel.onchange=()=>{const m=currentMods.find(x=>x.n===sel.dataset.brandMod),p=matchingProducts(m)[Number(sel.value)];const link=sel.parentElement.querySelector('.brand-site');link.hidden=!sel.value;if(p)link.href=p.url;});
 document.querySelectorAll('.add-mod').forEach(btn=>btn.onclick=()=>{selectedMods.has(btn.dataset.mod)?selectedMods.delete(btn.dataset.mod):selectedMods.add(btn.dataset.mod);renderMods();renderBuild()})
}
function gainEstimate(mods){const powerMods=mods.map(m=>({mod:m,pct:m.g.match(/(\d+)–(\d+)%/)})).filter(x=>x.pct).sort((a,b)=>Number(b.pct[2])-Number(a.pct[2]));if(!powerMods.length)return 'No direct power estimate';const [_,lo,hi]=powerMods[0].pct;const base=factoryHp();if(!base)return 'Confirm exact engine before estimating power';return `Up to ${lo}–${hi}% · +${Math.round(base*Number(lo)/100)}–${Math.round(base*Number(hi)/100)} hp*`}
function renderBuild(){
 const mods=currentMods.filter(m=>selectedMods.has(m.n));
 window.updateVisualGarage(mods, currentVehicle, window.__shopMatch?.body);
 const factoryRecord=vehicles[make.value]?.[model.value]?.[year.value];
 const fittedAmounts=mods.map(m=>moneyNums(m.fitted));
 const fittedCost=fittedAmounts.every(Boolean)?fittedAmounts.reduce((sum,[lo,hi])=>sum+Math.round((lo+hi)/2),0):null;
 window.shopUpdateDyno?.({key:JSON.stringify([make.value,model.value,year.value,engine.value,currentVehicle]),name:currentVehicle,kw:factoryRecord&&!factoryRecord[2]?.identityOnly&&Number.isFinite(factoryRecord[1])?factoryRecord[1]:null,profile:currentType,mods,fitted:estimate(mods,"fitted"),cost:fittedCost});
 $('buildCount').textContent=mods.length;$('partsTotal').textContent=estimate(mods,"parts");$('fittedTotal').textContent=estimate(mods,"fitted");$('gainTotal').textContent=mods.length?gainEstimate(mods):'Start selecting';
 $('buildOrder').innerHTML=mods.length?mods.sort((a,b)=>{const rank=x=>x.s==='support'?0:Number(x.s);return rank(a)-rank(b)}).map((m,i)=>`<li><span>${i+1}</span><div><strong>${m.n}</strong><small>${m.s==='support'?'Foundation / supporting upgrade':`Stage ${m.s} upgrade`}</small></div></li>`).join(''):'<li>Add upgrades below to create a recommended install order.</li>';
 $('legalAlert').textContent=stateRules[$('state').value];
}
function getStore(key){
 try{
  const legacyKey=key.replace('shopthebuild-', 'modmate-');
  const rows=JSON.parse(localStorage.getItem(key) ?? localStorage.getItem(legacyKey) ?? '[]');
  return Array.isArray(rows)?rows.filter(row=>row && typeof row.vehicle==='string' &&
   (key==='shopthebuild-garage'?Array.isArray(row.mods):typeof row.text==='string' && typeof row.name==='string' && Number.isInteger(row.rating) && row.rating>=1 && row.rating<=5)):[];
 }catch{return []}
}
function setStore(key,value){localStorage.setItem(key,JSON.stringify(value))}
function renderGarage(){const builds=getStore('shopthebuild-garage');$('garageList').innerHTML=builds.length?builds.map((b,i)=>`<div class="garage-item"><div><strong>${b.vehicle.replace(/[<>]/g,'')}</strong><small>${b.mods.length} upgrades · ${b.needsQuote?'Quote required':money(b.total)}</small></div><button type="button" data-load="${i}">Load</button><button class="remove" type="button" data-remove="${i}" aria-label="Remove saved build">×</button></div>`).join(''):'<div class="empty-state">No saved builds yet.</div>';$('garageList').querySelectorAll('[data-remove]').forEach(btn=>btn.onclick=()=>{const b=getStore('shopthebuild-garage');b.splice(Number(btn.dataset.remove),1);setStore('shopthebuild-garage',b);renderGarage()});$('garageList').querySelectorAll('[data-load]').forEach(btn=>btn.onclick=()=>loadSaved(getStore('shopthebuild-garage')[Number(btn.dataset.load)]))}
function loadSaved(saved){
 if(!saved || !Array.isArray(saved.mods))return;
 let {make:mk,model:mo,year:yr}=saved;
 if(!mk){
  // Older local builds stored only the display label.
  for(const [name,years] of Object.entries(legacyHoldenRecords))
   for(const period of Object.keys(years))
    if(saved.vehicle===`${period} Holden ${name}`) restoreLegacyVehicle('Holden',name,period);
  for(const [brand,models] of Object.entries(vehicles))
   for(const [name,years] of Object.entries(models))
    for(const period of Object.keys(years))
     if(saved.vehicle===`${period} ${brand} ${name}`) [mk,mo,yr]=[brand,name,period];
 }
 const record=vehicles[mk]?.[mo]?.[yr];
 if(!Array.isArray(record))return;
 window.shopForgetReport?.();
 make.value=mk;make.onchange();model.value=mo;model.onchange();year.value=yr;year.onchange();
 engine.value=record[0];
 if(saved.buildYear!=null){
  const span=yearSpan(yr);
  if(!span || !Number.isInteger(saved.buildYear) || saved.buildYear<span.start || saved.buildYear>span.end)return;
  window.__shopMatch={make:mk,model:mo,range:yr,buildYear:saved.buildYear,body:saved.body||'',engine:record[0]};
 }
 selectedMods.clear();
 saved.mods.forEach(x=>selectedMods.add(x));
 runVehicle();
}
function renderReviews(){const reviews=getStore('shopthebuild-reviews').filter(r=>r.vehicle===vehicleKey() || r.vehicle===`${year.value} ${make.value} ${model.value}`);$('reviewList').innerHTML=reviews.length?reviews.map(r=>`<blockquote><div>${'★'.repeat(r.rating)}<span>${'★'.repeat(5-r.rating)}</span></div><p>${r.text.replace(/[<>]/g,'')}</p><cite>${r.name.replace(/[<>]/g,'')} · ${r.vehicle}</cite></blockquote>`).join(''):'<div class="empty-state">No review saved for this vehicle yet.</div>'}
function runVehicle(){const d=vehicles[make.value][model.value][year.value],type=profile(d[0]);currentType=type;currentVehicle=vehicleKey();$('vehicleName').textContent=currentVehicle;$('vehicleSpec').textContent=d[0]+(window.__shopMatch&&window.__shopMatch.range?` · Factory years ${window.__shopMatch.range}`:'');const potential=d[2]?.identityOnly?'Not estimated':type==='turbo'?'10–25%':type==='diesel'?'10–20%':'3–10%';$('baseline').innerHTML=`<div class="stat"><small>Factory output*</small><strong>${Number.isFinite(d[1])?d[1]+' kW / '+Math.round(d[1]*1.34102)+' hp':'Confirm exact engine / variant'}</strong></div><div class="stat"><small>Sensible first step</small><strong>${type==='na'?'Tyres + health check':'Health check + tune'}</strong></div><div class="stat"><small>Typical early potential</small><strong>${potential}</strong></div>`;$('vehicleAdvice').innerHTML=d[2]?.identityOnly?'This entry identifies a vehicle family. Confirm the exact engine, transmission, body and build date before choosing performance products.':vehicleAdvice(type);currentMods=d[2]?.identityOnly?[]:modsFor(type).concat(listedParts(),configuredParts);
 for(const name of selectedMods)if(!currentMods.some(m=>m.n===name))selectedMods.delete(name);
 activeStage='all';renderMods();renderBuild();renderReviews();$('results').classList.remove('hidden');$('results').scrollIntoView({behavior:'smooth'});document.querySelectorAll('.stage-tabs button').forEach((b,i)=>b.classList.toggle('active',i===0));if(typeof window.applyPaywall==='function')window.applyPaywall()}
$('vehicleForm').onsubmit=e=>{e.preventDefault();if(currentVehicle&&currentVehicle!==vehicleKey())selectedMods.clear();runVehicle()};
document.querySelectorAll('.stage-tabs button').forEach(b=>b.onclick=()=>{document.querySelectorAll('.stage-tabs button').forEach(x=>x.classList.remove('active'));b.classList.add('active');activeStage=b.dataset.stage;renderMods()});
$('budget').onchange=renderMods;$('state').onchange=renderBuild;
$('saveBuild').onclick=()=>{if(!currentMods.some(m=>selectedMods.has(m.n)))return alert('Add at least one upgrade first.');const mods=currentMods.filter(m=>selectedMods.has(m.n)),builds=getStore('shopthebuild-garage');builds.unshift({...buildSnapshot(),vehicle:vehicleKey(),needsQuote:mods.some(m=>!moneyNums(m.fitted)),total:mods.reduce((n,m)=>n+moneyMid(m.fitted),0)});setStore('shopthebuild-garage',builds.slice(0,10));renderGarage();$('saveBuild').textContent='✓ Saved';setTimeout(()=>$('saveBuild').textContent='Save to garage',1500)};
$('shareBuild').onclick=async()=>{if(!currentMods.some(m=>selectedMods.has(m.n)))return alert('Add at least one upgrade first.');const data=btoa(unescape(encodeURIComponent(JSON.stringify(buildSnapshot()))));const url=`${location.origin}${location.pathname}?build=${encodeURIComponent(data)}`;try{await navigator.clipboard.writeText(url);$('shareBuild').textContent='✓ Link copied'}catch{prompt('Copy your build link:',url)}setTimeout(()=>$('shareBuild').textContent='Share build',1800)};
if($('workshopLocation')&&$('workshopSearch')){function updateWorkshopLink(){const place=$('workshopLocation').value.trim(),link=$('workshopSearch');if(!place){link.removeAttribute('href');link.setAttribute('aria-disabled','true');return}link.href=`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${$('workshopType').value} near ${place}, Australia`)}`;link.removeAttribute('aria-disabled')}
$('workshopLocation').addEventListener('input',updateWorkshopLink);
$('workshopType').addEventListener('change',updateWorkshopLink);
$('workshopLocation').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();updateWorkshopLink();if($('workshopSearch').href)$('workshopSearch').click()}});
$('workshopSearch').onclick=e=>{updateWorkshopLink();if(!$('workshopLocation').value.trim()){e.preventDefault();$('workshopLocation').focus();alert('Enter your suburb or postcode first.')}};}
$('reviewForm').onsubmit=e=>{e.preventDefault();const reviews=getStore('shopthebuild-reviews');reviews.unshift({vehicle:vehicleKey(),name:$('reviewName').value.trim(),rating:Number($('reviewRating').value),text:$('reviewText').value.trim()});setStore('shopthebuild-reviews',reviews.slice(0,50));e.target.reset();renderReviews()};
$('changeCar').onclick=()=>{$('finder').scrollIntoView({behavior:'smooth'});make.focus()};
renderGarage();
if($('workshopApplication')){
document.querySelectorAll('.choose-plan').forEach(btn=>btn.onclick=()=>{$('listingPlan').value=btn.dataset.plan;$('workshopApplication').scrollIntoView({behavior:'smooth',block:'center'});$('listingBusiness').focus()});
$('workshopApplication').onsubmit=e=>{e.preventDefault();const values={plan:$('listingPlan').value,business:$('listingBusiness').value.trim(),contact:$('listingContact').value.trim(),email:$('listingEmail').value.trim(),phone:$('listingPhone').value.trim(),location:$('listingLocation').value.trim(),website:$('listingWebsite').value.trim()||'Not supplied',specialty:$('listingSpecialty').value,details:$('listingDetails').value.trim()};const subject=`ShopTheBuild workshop application — ${values.business}`;const body=`WORKSHOP LISTING APPLICATION\n\nPreferred plan: ${values.plan}\nWorkshop: ${values.business}\nContact: ${values.contact}\nEmail: ${values.email}\nPhone: ${values.phone}\nLocation: ${values.location}\nWebsite/social: ${values.website}\nSpecialty: ${values.specialty}\n\nVehicles and services:\n${values.details}\n\nI confirm these details are accurate and I am authorised to submit this workshop.`;const inbox='hello@shopthebuild.com.au';$('applicationStatus').textContent='Your email app will open with the completed application. Review it, then press Send.';window.location.href=`mailto:${inbox}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`};
}
// Restore shared builds after the catalogue and report controls have initialised.
window.addEventListener('DOMContentLoaded',()=>{
 try{
  const shared=new URLSearchParams(location.search).get('build');
  if(shared){
   const b=JSON.parse(decodeURIComponent(escape(atob(shared))));
   restoreLegacyVehicle(b.make,b.model,b.year);
   loadSaved(b);
  }
 }catch{ /* Ignore incomplete shared plans. */ }
});
