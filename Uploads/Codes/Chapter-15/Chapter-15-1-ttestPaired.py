

#df=pd.read_csv("https://raw.githubusercontent.com/Psyc3000A/Data/refs/heads/main/nhanes.csv")


#df["BPDiastAvg"]=(df['DiastolicBloodPres1StRdgMmHg']+df['DiastolicBloodPres2NdRdgMmHg']+df['DiastolicBloodPres3RdRdgMmHg'])/3



result=pg.ttest(
    df.loc[df["time"] == "Pre", "score"],
    df.loc[df["time"] == "Post", "score"]
)
sns.boxplot(
    data=df,
    y="score",
    x="time",
    showmeans=True
)
table1=df.groupby("time")["score"].describe()