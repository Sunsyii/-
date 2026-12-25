package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class DocQaRequest implements Serializable {

    private Long userId;
    private List<Long> docIds;
    private String question;
    private Integer topK;
    private List<AiMessage> history = new java.util.ArrayList<>();
    private Boolean useRewrite = true;
    private Boolean useRerank = true;
    private Integer rrfK = 60;
    private Double bm25Weight = 1.0;
    private Double vectorWeight = 1.0;
    private Double exactWeight = 1.0;
    private String model;     // 为空 = Python 侧默认模型
    private String baseUrl;   // 为空 = Python 侧 .env 的地址
    private String apiKey;    // 为空 = Python 侧 .env 的密钥
}
