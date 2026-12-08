df=pd.read_csv("https://raw.githubusercontent.com/Psyc3000A/Data/refs/heads/main/nhanes.csv")

df["BPDiastAvg"]=(df['DiastolicBloodPres1StRdgMmHg']+df['DiastolicBloodPres2NdRdgMmHg']+df['DiastolicBloodPres3RdRdgMmHg'])/3

df = df.sample(n=200, random_state=123456789)

count=(df["BPDiastAvg"] > 80).sum()
nobs=(df["BPDiastAvg"] != 80).sum()

p_val=sm.stats.binom_test(
    count,
    nobs,
    prop=0.5,
    alternative='larger' # better use smaller
)

prop_hat=count/nobs # to replicate Poldrack's R (p, prop_hat, etc), otherwise only: 
#p=sm.stats.binom_test(count=(df["BPDiastAvg"] > 80).sum(),nobs=(df["BPDiastAvg"] != 80).sum(), prop=0.5)
