# Ames 房价估算

Vue 3 页面把社区、地面以上居住面积（平方米）和建成年份发给 Spring Boot。Spring Boot 调用本机 Python 服务，Python 启动时加载已经训练好的 `model/artifacts/ames-catboost.cbm`。输入 `NAmes`、`120` 和 `1965`，预估总价应为 `152587.49` 美元，单价为 `1271.56` 美元/平方米。

数据覆盖 2006–2010 年的美国爱荷华州 Ames 市，结果用于历史估价演示。训练过程见 [模型说明](model/README.md)。

## 在 PyCharm 和 IDEA 中开发

1. 在 PyCharm 打开 `model`，选择 Python 3.12 的虚拟环境。从新克隆的目录启动时，先在 `model` 目录创建环境并安装依赖。

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

   在同一目录启动 Python 服务。

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn service:app --host 127.0.0.1 --port 8010
   ```

2. 在 IDEA 中打开 `backend/pom.xml`，使用 Java 17，运行 `HousingApplication.main()`。后端默认端口为 `8087`。
3. 在 `frontend` 目录安装依赖并启动 Vite。打开 [开发页面](http://localhost:5173/)。

   ```powershell
   npm ci
   npm run dev
   ```

## 构建单一网页入口

在项目根目录执行以下命令。Spring Boot 会将已经构建的 Vue 文件打包进 JAR。

```powershell
npm --prefix frontend ci
npm --prefix frontend run build
mvn -f backend/pom.xml package
java -jar backend/target/house-price-web-0.1.0.jar
```

同时保持上述 Python 服务运行，打开 [房价估算网站](http://localhost:8087/)。打包后由 Spring Boot 同时提供页面和 API，无需启动 Vite。可通过 `WEB_PORT` 和 `MODEL_BASE_URL` 调整 Spring Boot 端口和 Python 服务地址。开发时改变后端端口，也可用 `VITE_API_TARGET` 设置 Vite 的代理目标。
