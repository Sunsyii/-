package com.just.studymate.service.impl;

import com.github.pagehelper.PageHelper;
import com.github.pagehelper.PageInfo;
import com.just.studymate.constant.MessageConstant;
import com.just.studymate.context.BaseContext;
import com.just.studymate.exception.ParameterErrorException;
import com.just.studymate.mapper.AnalyticsMapper;
import com.just.studymate.mapper.StudyRecordMapper;
import com.just.studymate.pojo.vo.KnowledgePointStatVO;
import com.just.studymate.pojo.vo.OverviewVO;
import com.just.studymate.pojo.vo.StudyRecordVO;
import com.just.studymate.pojo.vo.TrendVO;
import com.just.studymate.pojo.vo.WeakPointVO;
import com.just.studymate.result.PageResult;
import com.just.studymate.service.AnalyticsService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@Service
public class AnalyticsServiceImpl implements AnalyticsService {

    @Autowired
    private AnalyticsMapper analyticsMapper;
    @Autowired
    private StudyRecordMapper studyRecordMapper;

    @Override
    public OverviewVO overview() {
        Long userId = BaseContext.getCurrentId();
        OverviewVO vo = new OverviewVO();
        vo.setTotalQuestions(analyticsMapper.countUserMessages(userId));
        vo.setTotalSessions(analyticsMapper.countSessions(userId));
        vo.setTotalDocs(analyticsMapper.countReadyDocs(userId));
        vo.setTotalExercises(analyticsMapper.sumExerciseItems(userId));
        vo.setActiveDays(analyticsMapper.countActiveDays(userId));
        vo.setFirstUseDate(analyticsMapper.selectFirstUseDate(userId));
        return vo;
    }

    @Override
    public TrendVO trend(Integer days) {
        if (days == null || !List.of(7, 30, 90).contains(days)) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        Long userId = BaseContext.getCurrentId();
        LocalDate startDate = LocalDate.now().minusDays(days - 1L);

        Map<LocalDate, Long> countMap = new HashMap<>();
        for (TrendVO.TrendItemVO item : analyticsMapper.selectTrend(userId, startDate)) {
            countMap.put(item.getDate(), item.getQuestionCount());
        }

        List<TrendVO.TrendItemVO> items = new ArrayList<>();
        for (LocalDate date = startDate; !date.isAfter(LocalDate.now()); date = date.plusDays(1)) {
            TrendVO.TrendItemVO item = new TrendVO.TrendItemVO();
            item.setDate(date);
            item.setQuestionCount(countMap.getOrDefault(date, 0L));
            items.add(item);
        }

        TrendVO vo = new TrendVO();
        vo.setDays(days);
        vo.setItems(items);
        return vo;
    }

    @Override
    public List<KnowledgePointStatVO> knowledgePoints(Integer top) {
        if (top == null) {
            top = 10;
        }
        if (top < 1 || top > 50) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        List<KnowledgePointStatVO> items = analyticsMapper.selectTopKnowledge(BaseContext.getCurrentId(), top);
        long total = 0;
        for (KnowledgePointStatVO item : items) {
            total += item.getCount();
        }
        for (KnowledgePointStatVO item : items) {
            item.setPercent(total == 0 ? 0.0 : Math.round(item.getCount() * 10000.0 / total) / 100.0);
        }
        return items;
    }

    @Override
    public List<WeakPointVO> weakPoints() {
        List<WeakPointVO> items = analyticsMapper.selectWeakPoints(BaseContext.getCurrentId());
        for (WeakPointVO item : items) {
            if (item.getTotalCount() != null && item.getTotalCount() > 0) {
                double rate = item.getMasteredCount() * 100.0 / item.getTotalCount();
                item.setMasteryRate(Math.round(rate * 100.0) / 100.0);
            } else {
                item.setMasteryRate(0.0);
            }
        }
        return items;
    }

    @Override
    public PageResult<StudyRecordVO> records(String recordType, Integer page, Integer pageSize) {
        if (StringUtils.hasText(recordType)
                && !List.of("question", "doc_qa", "exercise", "summary", "advice").contains(recordType)) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        page = page == null || page < 1 ? 1 : page;
        pageSize = pageSize == null || pageSize < 1 ? 10 : (pageSize > 50 ? 50 : pageSize);
        PageHelper.startPage(page, pageSize);
        List<StudyRecordVO> list = studyRecordMapper.selectPage(BaseContext.getCurrentId(), recordType);
        PageInfo<StudyRecordVO> pageInfo = new PageInfo<>(list);
        return new PageResult<>(pageInfo.getTotal(), list);
    }
}
