package com.just.studymate.controller;

import com.just.studymate.pojo.vo.FavoriteVO;
import com.just.studymate.result.Result;
import com.just.studymate.service.FavoriteService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/favorites")
public class FavoriteController {

    @Autowired
    private FavoriteService favoriteService;

    @GetMapping
    public Result<List<FavoriteVO>> list() {
        return Result.success(favoriteService.list());
    }

    @PostMapping("/{docId}")
    public Result add(@PathVariable Long docId) {
        favoriteService.add(docId);
        return Result.success();
    }

    @DeleteMapping("/{docId}")
    public Result remove(@PathVariable Long docId) {
        favoriteService.remove(docId);
        return Result.success();
    }
}
