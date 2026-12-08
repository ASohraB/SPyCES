df = pd.DataFrame({
    "studyTime": [0.67, 1.00, 1.67, 2.00, 2.00, 1.67, 3.33, 4.00],
    "grade": [177, 100, 184, 180, 190, 207, 168, 393],
        "priorClass": [1, 0, 1, 0, 1, 0, 1, 0],

})

ols_result=smf.ols("grade ~ studyTime * priorClass", data=df).fit()
sl.code(ols_result.summary())
#sns.scatterplot(x=ols_result.fittedvalues,y= ols_result.resid)
#plt.axhline(0, color='red', linestyle='--')
sm.graphics.plot_regress_exog(ols_result, "studyTime")