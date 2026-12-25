package com.just.studymate.mapper;

import com.just.studymate.pojo.entity.ExerciseFeedback;

public interface ExerciseFeedbackMapper {

    void upsert(ExerciseFeedback feedback);
}
