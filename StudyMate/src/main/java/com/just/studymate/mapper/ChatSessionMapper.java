package com.just.studymate.mapper;

import com.just.studymate.pojo.entity.ChatSession;
import com.just.studymate.pojo.vo.SessionVO;
import org.apache.ibatis.annotations.Param;

import java.util.List;

public interface ChatSessionMapper {

    void insert(ChatSession session);

    ChatSession getById(Long id);

    List<SessionVO> selectPage(@Param("userId") Long userId);

    void updateTitle(@Param("id") Long id, @Param("title") String title);

    void touch(@Param("id") Long id);

    void deleteById(Long id);
}
