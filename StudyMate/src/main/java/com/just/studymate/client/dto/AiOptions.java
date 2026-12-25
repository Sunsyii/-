package com.just.studymate.client.dto;

/** Java → Python 请求里可携带的模型配置（用户自定义模型服务）。 */
public interface AiOptions {

    void setModel(String model);

    void setBaseUrl(String baseUrl);

    void setApiKey(String apiKey);
}
