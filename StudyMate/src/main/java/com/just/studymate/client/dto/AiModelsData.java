package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

/** Python /ai/models 返回的可选模型清单。 */
@Data
public class AiModelsData implements Serializable {

    private String defaultModel;
    private List<AiModelInfo> models;
}
