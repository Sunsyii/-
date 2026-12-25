package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;

@Data
public class CommunityPostDTO implements Serializable {
    private String postType;
    private String title;
    private String content;
    private Long docId;
}
