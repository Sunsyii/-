package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class AdviceRequest implements Serializable, AiOptions {

    private List<String> weakPoints;
    private String model;
    private String baseUrl;
    private String apiKey;
}
