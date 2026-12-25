package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.ArrayList;
import java.util.List;

@Data
public class SummaryRequest implements Serializable, AiOptions {

    private String knowledgePoint;
    private List<Long> docIds = new ArrayList<>();
    private String model;
    private String baseUrl;
    private String apiKey;
}
