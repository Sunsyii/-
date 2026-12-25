package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;

/** Python P11 /ai/test-model 请求。 */
@Data
public class AiTestModelRequest implements Serializable {

    private String model;
    private String baseUrl;
    private String apiKey;
}
