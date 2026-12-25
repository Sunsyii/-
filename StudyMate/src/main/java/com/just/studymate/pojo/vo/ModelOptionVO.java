package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;

/** 提问界面模型下拉框的一项。 */
@Data
public class ModelOptionVO implements Serializable {

    private String id;
    private String label;
}
