package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.ArrayList;
import java.util.List;

@Data
public class ExerciseRequest implements Serializable, AiOptions {

    private String knowledgePoint;
    private List<Long> docIds = new ArrayList<>();
    private Integer count;
    private String difficulty;
    private String questionType;
    private String model;
    private String baseUrl;
    private String apiKey;
}
