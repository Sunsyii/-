package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;
import java.util.Map;

@Data
public class RagSampleDTO implements Serializable {
    private String name;
    private String query;
    private List<Long> docIds;
    private Map<String, Object> config;
}
