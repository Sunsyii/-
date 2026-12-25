package com.just.studymate.service;

import com.just.studymate.pojo.dto.AdviceDTO;
import com.just.studymate.pojo.dto.ExerciseDTO;
import com.just.studymate.pojo.dto.ExerciseFeedbackDTO;
import com.just.studymate.pojo.dto.SummaryDTO;
import com.just.studymate.pojo.vo.AdviceResultVO;
import com.just.studymate.pojo.vo.ExerciseResultVO;
import com.just.studymate.pojo.vo.GenerateRecordDetailVO;
import com.just.studymate.pojo.vo.GenerateRecordVO;
import com.just.studymate.pojo.vo.SummaryResultVO;
import com.just.studymate.result.PageResult;

public interface GenerateService {

    ExerciseResultVO exercise(ExerciseDTO exerciseDTO);

    SummaryResultVO summary(SummaryDTO summaryDTO);

    AdviceResultVO advice(AdviceDTO adviceDTO);

    PageResult<GenerateRecordVO> records(String type, Integer page, Integer pageSize);

    GenerateRecordDetailVO recordDetail(Long recordId);

    void feedback(ExerciseFeedbackDTO exerciseFeedbackDTO);
}
