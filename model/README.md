# Ames 房价预测演示

使用 Dean De Cock 在 2011 年发表的 Ames Housing 数据。原始数据来自美国爱荷华州 Ames 市估价部门，覆盖 2006–2010 年的住宅成交，价格单位是美元。项目中的 TSV 来自公开镜像。[原始论文](https://jse.amstat.org/v19n3/decock.pdf) · [数据镜像](https://github.com/at-tan/Cracking_Ames_Housing_OLS/blob/master/Data/AmesHousing.txt) · [字段说明](https://github.com/webartifex/ames-housing/blob/main/data/data_documentation.txt)

脚本使用 `Normal` 常规成交记录。输入是社区代码、地面以上居住面积和建成年份。原始面积从平方英尺换算为平方米。这里的居住面积采用 Ames 数据口径，不含地下室。训练时用 2009 年的记录选择迭代轮数，再用 2006–2009 年重新拟合，最后单独在 2010 年的记录上测试。基准用训练集的社区成交单价中位数乘以面积，缺少该社区时使用全市中位数。

仓库提供已训练的模型。需要重新训练时，在 `model` 目录用 PowerShell 下载原始数据，再运行训练脚本。

```powershell
New-Item -ItemType Directory -Force data | Out-Null
Invoke-WebRequest 'https://raw.githubusercontent.com/at-tan/Cracking_Ames_Housing_OLS/master/Data/AmesHousing.txt' -OutFile data/ames-housing.tsv
.\.venv\Scripts\python.exe house_prices.py train
.\.venv\Scripts\python.exe house_prices.py predict --neighborhood NAmes --area-m2 120 --year-built 1965
```

训练生成 `artifacts/ames-catboost.cbm` 和 `artifacts/ames-metrics.json`。报告包含测试误差、样本数和可选社区代码。预测命令返回预估总价和每平方米单价，均以美元计。价格反映该历史数据中的 Ames 市场，用于项目演示。
