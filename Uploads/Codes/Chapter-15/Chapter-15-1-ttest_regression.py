

df=pd.read_csv("https://raw.githubusercontent.com/Psyc3000A/Data/refs/heads/main/nhanes.csv")


df["BPDiastAvg"]=(df['DiastolicBloodPres1StRdgMmHg']+df['DiastolicBloodPres2NdRdgMmHg']+df['DiastolicBloodPres3RdRdgMmHg'])/3



sl.code(smf.ols(
    "BPDiastAvg ~ SmokedTobaccoLast5Days",
    data=df
).fit().summary())