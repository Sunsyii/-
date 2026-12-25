package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class FavoriteVO implements Serializable {
    private Long id;
    private Long docId;
    private String fileName;
    private String course;
    private String chapter;
    private String version;
    private LocalDateTime createTime;
}
