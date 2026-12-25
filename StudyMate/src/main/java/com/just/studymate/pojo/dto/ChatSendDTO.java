package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class ChatSendDTO implements Serializable {

    private Long sessionId;   // 为空 = 新会话
    private String content;   // 1~2000 字
    private String model;     // 可选：本次回答使用的模型，为空 = 后端默认模型
    private List<Long> docIds; // 可选：1~5 篇资料；非空时自动走资料增强问答（RAG）
}
