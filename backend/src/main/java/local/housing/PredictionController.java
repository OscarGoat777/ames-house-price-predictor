package local.housing;

import java.util.List;
import java.util.Map;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api")
class PredictionController {
    private final RestClient model;

    PredictionController(@Value("${model.base-url}") String baseUrl) {
        var factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(2_000);
        factory.setReadTimeout(5_000);
        model = RestClient.builder().baseUrl(baseUrl).requestFactory(factory).build();
    }

    @GetMapping("/model-info")
    ModelInfo modelInfo() {
        return readModelResponse(model.get().uri("/model-info"), ModelInfo.class);
    }

    @PostMapping("/predictions")
    Estimate predict(@RequestBody HousingInput input) {
        if (input.neighborhood == null || input.neighborhood.isBlank()
                || input.areaM2 == null || !Double.isFinite(input.areaM2) || input.areaM2 <= 0
                || input.yearBuilt == null || !Double.isFinite(input.yearBuilt)
                || input.yearBuilt < 1 || input.yearBuilt != Math.rint(input.yearBuilt)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "请选择社区，并填写有效的面积和建成年份。");
        }
        return readModelResponse(model.post().uri("/predict").body(input), Estimate.class);
    }

    private <T> T readModelResponse(RestClient.RequestHeadersSpec<?> request, Class<T> type) {
        try {
            T result = request.retrieve()
                    .onStatus(status -> status.value() == 422, (req, res) -> {
                        throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "请检查社区、面积和建成年份是否在支持范围内。");
                    })
                    .body(type);
            if (result == null) {
                throw new ResponseStatusException(HttpStatus.BAD_GATEWAY, "模型返回了空结果，请稍后重试。");
            }
            return result;
        } catch (ResourceAccessException exception) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "暂时无法连接估价模型，请稍后重试。", exception);
        } catch (RestClientException exception) {
            throw new ResponseStatusException(HttpStatus.BAD_GATEWAY, "估价服务暂时无法返回结果，请稍后重试。", exception);
        }
    }

    @ExceptionHandler(ResponseStatusException.class)
    ResponseEntity<Map<String, String>> error(ResponseStatusException exception) {
        return ResponseEntity.status(exception.getStatusCode()).body(Map.of("message", exception.getReason()));
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    ResponseEntity<Map<String, String>> invalidBody() {
        return ResponseEntity.badRequest().body(Map.of("message", "无法读取房屋资料，请检查输入。"));
    }

    public static class HousingInput {
        public String neighborhood;
        public Double areaM2;
        public Double yearBuilt;
    }

    public static class ModelInfo {
        public List<String> neighborhoods;
        public int maxYearBuilt;
        public int dataStartYear;
        public int dataEndYear;
    }

    public static class Estimate {
        public double totalUsd;
        public double unitUsdPerM2;
    }
}
