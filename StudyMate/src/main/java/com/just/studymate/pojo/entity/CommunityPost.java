package com.just.studymate.pojo.entity;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class CommunityPost implements Serializable {

    private Long id;
    private Long userId;
    private String postType;       // question / resource
    private String title;
    private String content;
    private Long docId;            // resource 帖引用的个人资料
    private Integer likeCount;
    private Integer commentCount;
    private Integer shareCount;
    private Integer downloadCount;
    private String visibility;     // PUBLIC 所有用户可见 / PRIVATE 仅发布者本人可见
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
