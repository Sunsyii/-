package com.just.studymate.controller;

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
import com.just.studymate.result.Result;
import com.just.studymate.service.GenerateService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/generate")
@Slf4j
public class GenerateController {

    @Autowired
    private GenerateService generateService;

    @PostMapping("/exercise")
    public Result<ExerciseResultVO> exercise(@RequestBody ExerciseDTO exerciseDTO) {
        log.info("生成练习题：{}", exerciseDTO);
        return Result.success(generateService.exercise(exerciseDTO));
    }

    @PostMapping("/summary")
    public Result<SummaryResultVO> summary(@RequestBody SummaryDTO summaryDTO) {
        log.info("生成知识点总结：{}", summaryDTO);
        return Result.success(generateService.summary(summaryDTO));
    }

    @PostMapping("/advice")
    public Result<AdviceResultVO> advice(@RequestBody AdviceDTO adviceDTO) {
        log.info("生成学习建议：{}", adviceDTO);
        return Result.success(generateService.advice(adviceDTO));
    }

    @GetMapping("/records")
    public Result<PageResult<GenerateRecordVO>> records(@RequestParam(required = false) String type,
                                                        @RequestParam(defaultValue = "1") Integer page,
                                                        @RequestParam(defaultValue = "10") Integer pageSize) {
        return Result.success(generateService.records(type, page, pageSize));
    }

    @GetMapping("/records/{recordId}")
    public Result<GenerateRecordDetailVO> recordDetail(@PathVariable Long recordId) {
        return Result.success(generateService.recordDetail(recordId));
    }

    @PostMapping("/exercise/feedback")
    public Result feedback(@RequestBody ExerciseFeedbackDTO exerciseFeedbackDTO) {
        log.info("练习题掌握反馈：{}", exerciseFeedbackDTO);
        generateService.feedback(exerciseFeedbackDTO);
        return Result.success();
    }
}
