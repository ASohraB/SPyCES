

df=pd.read_csv("https://raw.githubusercontent.com/Psyc3000A/Data/refs/heads/main/nhanes.csv")


df["BPDiastAvg"]=(df['DiastolicBloodPres1StRdgMmHg']+df['DiastolicBloodPres2NdRdgMmHg']+df['DiastolicBloodPres3RdRdgMmHg'])/3



result=pg.ttest(
    df.loc[df["SmokedTobaccoLast5Days"] == 0, "BPDiastAvg"],
    df.loc[df["SmokedTobaccoLast5Days"] == 1, "BPDiastAvg"]
)
sns.boxplot(
    data=df,
    y="BPDiastAvg",
    x="SmokedTobaccoLast5Days",
    showmeans=True
)
table1=df.groupby("SmokedTobaccoLast5Days")["BPDiastAvg"].describe()