package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;

@Data
public class DocMetadataDTO implements Serializable {
    private String course;
    private String chapter;
    private String version;
}
