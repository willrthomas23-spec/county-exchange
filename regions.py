"""State names and the four US Census Bureau regions, used by the region and state filter."""

STATE_NAMES = dict(AL="Alabama", AK="Alaska", AZ="Arizona", AR="Arkansas", CA="California", CO="Colorado", CT="Connecticut", DE="Delaware",
                   DC="District of Columbia", FL="Florida", GA="Georgia", HI="Hawaii", ID="Idaho", IL="Illinois", IN="Indiana", IA="Iowa",
                   KS="Kansas", KY="Kentucky", LA="Louisiana", ME="Maine", MD="Maryland", MA="Massachusetts", MI="Michigan", MN="Minnesota",
                   MS="Mississippi", MO="Missouri", MT="Montana", NE="Nebraska", NV="Nevada", NH="New Hampshire", NJ="New Jersey",
                   NM="New Mexico", NY="New York", NC="North Carolina", ND="North Dakota", OH="Ohio", OK="Oklahoma", OR="Oregon",
                   PA="Pennsylvania", RI="Rhode Island", SC="South Carolina", SD="South Dakota", TN="Tennessee", TX="Texas", UT="Utah",
                   VT="Vermont", VA="Virginia", WA="Washington", WV="West Virginia", WI="Wisconsin", WY="Wyoming", PR="Puerto Rico")

# the four US Census Bureau regions
REGIONS = {
    "Northeast": ["CT", "ME", "MA", "NH", "RI", "VT", "NJ", "NY", "PA"],
    "Midwest": ["IL", "IN", "MI", "OH", "WI", "IA", "KS", "MN", "MO", "NE", "ND", "SD"],
    "South": ["DE", "DC", "FL", "GA", "MD", "NC", "SC", "VA", "WV", "AL", "KY", "MS", "TN", "AR", "LA", "OK", "TX"],
    "West": ["AZ", "CO", "ID", "MT", "NV", "NM", "UT", "WY", "AK", "CA", "HI", "OR", "WA"],
}


def percentile_scores(df):
    """0 to 100 per factor, 100 for the best county with a value; NaN where the county has no value."""
    P = pd.DataFrame(index=df.index)
    for f in FACTORS:
        s = df[f["col"]]
        n = s.notna().sum()
        rank = s.rank(method="average", ascending=f["higher"])   # rank 1 = worst, rank n = best
        P[f["key"]] = (rank - 1) / (n - 1) * 100
    return P


def fit_scores(df, weights):
    """weights: dict key -> share (sum 1), used as given.
    Returns the percentile frame, the fit score, a True/False column saying the county has every weighted factor, and the
    contribution of each factor in score points (weight x score). A county missing a value for a factor with weight above 0
    has no fit score."""
    P = percentile_scores(df)
    w = pd.Series({k: weights.get(k, 0.0) for k in KEYS})
    needed = [k for k in KEYS if w[k] > 0]
    complete = P[needed].notna().all(axis=1)
    contrib = P.fillna(0).mul(w, axis=1)          # a factor with weight 0 adds nothing, whether or not it has a value
    fit = contrib.sum(axis=1).where(complete)
    contrib = contrib.where(complete)
    return P, fit, complete, contrib
