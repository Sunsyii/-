package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class AiChatData implements Serializable {

    private String answer;
    private List<String> knowledgePoints;
    private String model;     // 实际调用所用模型
}
