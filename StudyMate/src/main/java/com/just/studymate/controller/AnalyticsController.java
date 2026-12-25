package com.just.studymate.controller;

import com.just.studymate.pojo.vo.KnowledgePointStatVO;
import com.just.studymate.pojo.vo.OverviewVO;
import com.just.studymate.pojo.vo.StudyRecordVO;
import com.just.studymate.pojo.vo.TrendVO;
import com.just.studymate.pojo.vo.WeakPointVO;
import com.just.studymate.result.PageResult;
import com.just.studymate.result.Result;
import com.just.studymate.service.AnalyticsService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
public class AnalyticsController {

    @Autowired
    private AnalyticsService analyticsService;

    @GetMapping("/api/analytics/overview")
    public Result<OverviewVO> overview() {
        return Result.success(analyticsService.overview());
    }

    @GetMapping("/api/analytics/trend")
    public Result<TrendVO> trend(@RequestParam Integer days) {
        return Result.success(analyticsService.trend(days));
    }

    @GetMapping("/api/analytics/knowledge-points")
    public Result<List<KnowledgePointStatVO>> knowledgePoints(@RequestParam(defaultValue = "10") Integer top) {
        return Result.success(analyticsService.knowledgePoints(top));
    }

    @GetMapping("/api/analytics/weak-points")
    public Result<List<WeakPointVO>> weakPoints() {
        return Result.success(analyticsService.weakPoints());
    }

    @GetMapping("/api/records")
    public Result<PageResult<StudyRecordVO>> records(@RequestParam(required = false) String recordType,
                                                     @RequestParam(defaultValue = "1") Integer page,
                                                     @RequestParam(defaultValue = "10") Integer pageSize) {
        return Result.success(analyticsService.records(recordType, page, pageSize));
    }
}
