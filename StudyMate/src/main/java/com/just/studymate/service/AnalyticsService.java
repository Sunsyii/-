package com.just.studymate.service;

import com.just.studymate.pojo.vo.KnowledgePointStatVO;
import com.just.studymate.pojo.vo.OverviewVO;
import com.just.studymate.pojo.vo.StudyRecordVO;
import com.just.studymate.pojo.vo.TrendVO;
import com.just.studymate.pojo.vo.WeakPointVO;
import com.just.studymate.result.PageResult;

import java.util.List;

public interface AnalyticsService {

    OverviewVO overview();

    TrendVO trend(Integer days);

    List<KnowledgePointStatVO> knowledgePoints(Integer top);

    List<WeakPointVO> weakPoints();

    PageResult<StudyRecordVO> records(String recordType, Integer page, Integer pageSize);
}
