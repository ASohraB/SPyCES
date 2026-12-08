

df=pd.read_csv("https://raw.githubusercontent.com/Psyc3000A/Data/refs/heads/main/nhanes.csv")


df["BPDiastAvg"]=(df['DiastolicBloodPres1StRdgMmHg']+df['DiastolicBloodPres2NdRdgMmHg']+df['DiastolicBloodPres3RdRdgMmHg'])/3


result=pg.ttest (df['BPDiastAvg'], 80)
#pg.power_ttest(d=0.5, power=0.80, alpha=0.05) # medium effect size, d
