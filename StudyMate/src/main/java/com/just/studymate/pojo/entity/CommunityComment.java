package com.just.studymate.pojo.entity;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class CommunityComment implements Serializable {

    private Long id;
    private Long postId;
    private Long userId;           // AI 回答为空
    private String commentType;    // user / ai
    private String content;
    private String aiModel;
    private Integer likeCount;
    private LocalDateTime createTime;
}
