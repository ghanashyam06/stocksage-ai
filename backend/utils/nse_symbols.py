"""
NSE/BSE symbol lookup table for search.
Maps company name keywords → NSE ticker symbols.
Covers NIFTY 500 + popular mid/small caps.
"""

# (NSE_SYMBOL, DISPLAY_NAME, SECTOR)
NSE_STOCKS = [
    # NIFTY 50
    ("RELIANCE",    "Reliance Industries",           "Energy"),
    ("TCS",         "Tata Consultancy Services",     "Technology"),
    ("HDFCBANK",    "HDFC Bank",                     "Finance"),
    ("BHARTIARTL",  "Bharti Airtel",                 "Telecom"),
    ("ICICIBANK",   "ICICI Bank",                    "Finance"),
    ("INFOSYS",     "Infosys",                       "Technology"),
    ("INFY",        "Infosys",                       "Technology"),
    ("SBIN",        "State Bank of India",           "Finance"),
    ("HINDUNILVR",  "Hindustan Unilever",            "FMCG"),
    ("ITC",         "ITC Limited",                   "FMCG"),
    ("LT",          "Larsen & Toubro",               "Infrastructure"),
    ("KOTAKBANK",   "Kotak Mahindra Bank",           "Finance"),
    ("AXISBANK",    "Axis Bank",                     "Finance"),
    ("ASIANPAINT",  "Asian Paints",                  "Consumer"),
    ("MARUTI",      "Maruti Suzuki",                 "Auto"),
    ("SUNPHARMA",   "Sun Pharmaceutical",            "Pharma"),
    ("TITAN",       "Titan Company",                 "Consumer"),
    ("ULTRACEMCO",  "UltraTech Cement",              "Materials"),
    ("NESTLEIND",   "Nestle India",                  "FMCG"),
    ("BAJFINANCE",  "Bajaj Finance",                 "Finance"),
    ("BAJAJFINSV",  "Bajaj Finserv",                 "Finance"),
    ("WIPRO",       "Wipro",                         "Technology"),
    ("HCLTECH",     "HCL Technologies",              "Technology"),
    ("TECHM",       "Tech Mahindra",                 "Technology"),
    ("ONGC",        "ONGC",                          "Energy"),
    ("NTPC",        "NTPC",                          "Energy"),
    ("POWERGRID",   "Power Grid Corporation",        "Energy"),
    ("COALINDIA",   "Coal India",                    "Materials"),
    ("JSWSTEEL",    "JSW Steel",                     "Materials"),
    ("TATASTEEL",   "Tata Steel",                    "Materials"),
    ("TATACONSUM",  "Tata Consumer Products",        "FMCG"),
    ("TATAMOTORS",  "Tata Motors",                   "Auto"),
    ("M&M",         "Mahindra & Mahindra",           "Auto"),
    ("HEROMOTOCO",  "Hero MotoCorp",                 "Auto"),
    ("EICHERMOT",   "Eicher Motors",                 "Auto"),
    ("APOLLOHOSP",  "Apollo Hospitals",              "Healthcare"),
    ("DRREDDY",     "Dr. Reddy's Laboratories",      "Pharma"),
    ("CIPLA",       "Cipla",                         "Pharma"),
    ("DIVISLAB",    "Divi's Laboratories",           "Pharma"),
    ("ADANIENT",    "Adani Enterprises",             "Conglomerate"),
    ("ADANIPORTS",  "Adani Ports",                   "Infrastructure"),
    ("ADANIGREEN",  "Adani Green Energy",            "Energy"),
    ("ADANITRANS",  "Adani Transmission",            "Energy"),
    ("GRASIM",      "Grasim Industries",             "Materials"),
    ("INDUSINDBK",  "IndusInd Bank",                 "Finance"),
    ("SHREECEM",    "Shree Cement",                  "Materials"),
    ("BRITANNIA",   "Britannia Industries",          "FMCG"),
    ("BPCL",        "Bharat Petroleum",              "Energy"),
    ("IOC",         "Indian Oil Corporation",        "Energy"),
    ("HDFCLIFE",    "HDFC Life Insurance",           "Finance"),
    ("SBILIFE",     "SBI Life Insurance",            "Finance"),
    ("ICICIPRULI",  "ICICI Prudential Life",         "Finance"),
    # NIFTY Next 50 / popular
    ("ZOMATO",      "Zomato",                        "Consumer"),
    ("NYKAA",       "Nykaa (FSN E-Commerce)",        "Consumer"),
    ("POLICYBZR",   "PB Fintech (PolicyBazaar)",     "Finance"),
    ("PAYTM",       "Paytm (One97 Communications)",  "Finance"),
    ("DMART",       "Avenue Supermarts (D-Mart)",    "Retail"),
    ("IRCTC",       "IRCTC",                         "Travel"),
    ("PIIND",       "PI Industries",                 "Chemicals"),
    ("MARICO",      "Marico",                        "FMCG"),
    ("GODREJCP",    "Godrej Consumer Products",      "FMCG"),
    ("DABUR",       "Dabur India",                   "FMCG"),
    ("COLPAL",      "Colgate-Palmolive India",       "FMCG"),
    ("PIDILITIND",  "Pidilite Industries",           "Materials"),
    ("BERGEPAINT",  "Berger Paints",                 "Consumer"),
    ("PAGEIND",     "Page Industries",               "Consumer"),
    ("MUTHOOTFIN",  "Muthoot Finance",               "Finance"),
    ("CHOLAFIN",    "Cholamandalam Investment",      "Finance"),
    ("LTIM",        "LTIMindtree",                   "Technology"),
    ("MPHASIS",     "Mphasis",                       "Technology"),
    ("COFORGE",     "Coforge",                       "Technology"),
    ("PERSISTENT",  "Persistent Systems",            "Technology"),
    ("TATAPOWER",   "Tata Power",                    "Energy"),
    ("CANBK",       "Canara Bank",                   "Finance"),
    ("PNB",         "Punjab National Bank",          "Finance"),
    ("BANKBARODA",  "Bank of Baroda",                "Finance"),
    ("FEDERALBNK",  "Federal Bank",                  "Finance"),
    ("IDFCFIRSTB",  "IDFC First Bank",               "Finance"),
    ("YESBANK",     "Yes Bank",                      "Finance"),
    ("RBLBANK",     "RBL Bank",                      "Finance"),
    ("SAIL",        "Steel Authority of India",      "Materials"),
    ("HINDALCO",    "Hindalco Industries",           "Materials"),
    ("VEDL",        "Vedanta",                       "Materials"),
    ("NMDC",        "NMDC",                          "Materials"),
    ("GAIL",        "GAIL India",                    "Energy"),
    ("PETRONET",    "Petronet LNG",                  "Energy"),
    ("CONCOR",      "Container Corporation",         "Infrastructure"),
    ("IRFC",        "Indian Railway Finance Corp",   "Finance"),
    ("RECLTD",      "REC Limited",                   "Finance"),
    ("PFC",         "Power Finance Corporation",     "Finance"),
    ("HAL",         "Hindustan Aeronautics",         "Defence"),
    ("BEL",         "Bharat Electronics",            "Defence"),
    ("BHEL",        "Bharat Heavy Electricals",      "Infrastructure"),
    ("OFSS",        "Oracle Financial Services",     "Technology"),
    ("INOXWIND",    "Inox Wind",                     "Energy"),
    ("TRENT",       "Trent (Tata Retail)",           "Retail"),
    ("LICI",        "LIC of India",                  "Finance"),
    ("MOTHERSON",   "Motherson Sumi Wiring",         "Auto"),
    ("APOLLOTYRE",  "Apollo Tyres",                  "Auto"),
    ("MRF",         "MRF",                           "Auto"),
    ("EXIDEIND",    "Exide Industries",              "Auto"),
    ("ESCORTS",     "Escorts Kubota",                "Auto"),
    ("ASHOKLEY",    "Ashok Leyland",                 "Auto"),
    ("TVSMOTORS",   "TVS Motor Company",             "Auto"),
    ("BAJAJ-AUTO",  "Bajaj Auto",                    "Auto"),
    ("LUPIN",       "Lupin",                         "Pharma"),
    ("AUROPHARMA",  "Aurobindo Pharma",              "Pharma"),
    ("TORNTPHARM",  "Torrent Pharmaceuticals",       "Pharma"),
    ("ALKEM",       "Alkem Laboratories",            "Pharma"),
    ("LALPATHLAB",  "Dr. Lal PathLabs",              "Healthcare"),
    ("METROPOLIS",  "Metropolis Healthcare",         "Healthcare"),
    ("MAXHEALTH",   "Max Healthcare",                "Healthcare"),
    ("FORTIS",      "Fortis Healthcare",             "Healthcare"),
    ("NHPC",        "NHPC",                          "Energy"),
    ("SJVN",        "SJVN",                          "Energy"),
    ("CESC",        "CESC",                          "Energy"),
    ("TORNTPOWER",  "Torrent Power",                 "Energy"),
]

def search_symbol(query: str) -> list:
    """
    Search NSE stocks by ticker symbol or company name.
    Returns list of (nse_symbol, display_name, sector) sorted by relevance.
    """
    q = query.strip().upper().replace(" ", "")
    results = []

    for sym, name, sector in NSE_STOCKS:
        sym_clean = sym.replace("-", "").replace("&", "")
        q_clean   = q.replace("-", "").replace("&", "")
        name_up   = name.upper().replace(" ", "")

        score = 0
        # Exact ticker match
        if sym_clean == q_clean:
            score = 100
        # Ticker starts with query
        elif sym_clean.startswith(q_clean):
            score = 80
        # Name starts with query
        elif name_up.startswith(q_clean):
            score = 70
        # Ticker contains query
        elif q_clean in sym_clean:
            score = 50
        # Name contains query
        elif q_clean in name_up:
            score = 30

        if score > 0:
            results.append((score, sym, name, sector))

    results.sort(key=lambda x: -x[0])
    return [(sym, name, sector) for _, sym, name, sector in results[:8]]
