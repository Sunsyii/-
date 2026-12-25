package com.just.studymate.mapper;

import com.just.studymate.pojo.vo.KnowledgePointStatVO;
import com.just.studymate.pojo.vo.TrendVO;
import com.just.studymate.pojo.vo.WeakPointVO;
import org.apache.ibatis.annotations.Param;

import java.time.LocalDate;
import java.util.List;

public interface AnalyticsMapper {

    Long countUserMessages(@Param("userId") Long userId);

    Long countSessions(@Param("userId") Long userId);

    Long countReadyDocs(@Param("userId") Long userId);

    Long sumExerciseItems(@Param("userId") Long userId);

    Long countActiveDays(@Param("userId") Long userId);

    LocalDate selectFirstUseDate(@Param("userId") Long userId);

    List<TrendVO.TrendItemVO> selectTrend(@Param("userId") Long userId, @Param("startDate") LocalDate startDate);

    List<KnowledgePointStatVO> selectTopKnowledge(@Param("userId") Long userId, @Param("top") Integer top);

    List<WeakPointVO> selectWeakPoints(@Param("userId") Long userId);
}
