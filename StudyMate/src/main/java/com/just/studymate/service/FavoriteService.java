package com.just.studymate.service;

import com.just.studymate.constant.MessageConstant;
import com.just.studymate.context.BaseContext;
import com.just.studymate.exception.BaseException;
import com.just.studymate.mapper.DocMapper;
import com.just.studymate.mapper.FavoriteMapper;
import com.just.studymate.pojo.entity.Doc;
import com.just.studymate.pojo.vo.FavoriteVO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
public class FavoriteService {

    @Autowired
    private FavoriteMapper favoriteMapper;
    @Autowired
    private DocMapper docMapper;

    public List<FavoriteVO> list() {
        return favoriteMapper.listByUser(BaseContext.getCurrentId());
    }

    public void add(Long docId) {
        Doc doc = docMapper.getById(docId);
        if (doc == null) {
            throw new BaseException(MessageConstant.DOC_NOT_FOUND);
        }
        boolean shared = doc.getIsShared() != null && doc.getIsShared() == 1;
        if (!shared && !doc.getUserId().equals(BaseContext.getCurrentId())) {
            throw new BaseException(MessageConstant.NO_PERMISSION);
        }
        favoriteMapper.add(BaseContext.getCurrentId(), docId);
    }

    public void remove(Long docId) {
        favoriteMapper.remove(BaseContext.getCurrentId(), docId);
    }
}
