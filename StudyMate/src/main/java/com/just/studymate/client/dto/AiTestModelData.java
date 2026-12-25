package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;

/** Python P11 /ai/test-model 返回。 */
@Data
public class AiTestModelData implements Serializable {

    private Boolean ok;
    private String model;
    private String baseUrl;
    private String reply;
}
