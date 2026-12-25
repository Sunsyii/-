package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class SummaryData implements Serializable {

    private String summary;
    private List<String> keyPoints;
}
