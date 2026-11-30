
results_df = pd.DataFrame()

for i in range(500):

    X = np.random.normal(size=100)
    Y = 0.30 * X + np.random.normal(size=100) #
    #Y = 0.30 * X + np.sqrt(1 - rho**2) + np.random.normal(size=100) * #uncomment if correlation 
    np.random.normal(size=100)

    model = smf.ols("Y ~ X", pd.DataFrame({"Y": Y, "X": X})).fit()

    results_df.loc[i, "p"] = model.pvalues["X"]
    #results_df.loc[i, "p"] = (pg.corr(X, Y)["p-val"][0]) #for correlation or only pg.power_corr(r=0.30,power=0.80,alpha=0.05)

sl.code((results_df["p"] < 0.05).mean())