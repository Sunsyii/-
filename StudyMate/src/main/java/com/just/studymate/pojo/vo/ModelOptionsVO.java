package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

/** 提问界面可切换的模型清单。 */
@Data
public class ModelOptionsVO implements Serializable {

    private String defaultModel;
    private List<ModelOptionVO> models;
}
