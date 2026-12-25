package com.just.studymate.controller;

import com.just.studymate.pojo.dto.FeedbackStatusDTO;
import com.just.studymate.pojo.dto.AdminUserUpdateDTO;
import com.just.studymate.pojo.dto.ContentReportHandleDTO;
import com.just.studymate.pojo.vo.AdminUserVO;
import com.just.studymate.pojo.vo.DocFeedbackVO;
import com.just.studymate.pojo.vo.FeedbackVO;
import com.just.studymate.pojo.vo.ContentReportVO;
import com.just.studymate.result.Result;
import com.just.studymate.service.AdminService;
import com.just.studymate.service.DocFeedbackService;
import com.just.studymate.service.CommunityService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.bind.annotation.RequestParam;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/admin")
public class AdminController {

    @Autowired
    private AdminService adminService;
    @Autowired
    private DocFeedbackService docFeedbackService;
    @Autowired
    private CommunityService communityService;

    @GetMapping("/users")
    public Result<List<AdminUserVO>> users() {
        return Result.success(adminService.listUsers());
    }

    @PutMapping("/users/{userId}/role")
    public Result updateRole(@PathVariable Long userId, @RequestBody Map<String, String> body) {
        adminService.updateRole(userId, body.get("role"));
        return Result.success();
    }

    @PutMapping("/users/{userId}")
    public Result updateUser(@PathVariable Long userId, @RequestBody AdminUserUpdateDTO dto) {
        adminService.updateUser(userId, dto);
        return Result.success();
    }

    @GetMapping("/reports")
    public Result<List<ContentReportVO>> reports(@RequestParam(required = false) String status) {
        return Result.success(communityService.listReports(status));
    }

    @PutMapping("/reports/{id}")
    public Result handleReport(@PathVariable Long id, @RequestBody ContentReportHandleDTO dto) {
        communityService.handleReport(id, dto);
        return Result.success();
    }

    @GetMapping("/feedback/badcases")
    public Result<List<FeedbackVO>> badcases() {
        return Result.success(adminService.listBadcases());
    }

    @GetMapping("/feedback/stats")
    public Result<Map<String, Object>> stats() {
        return Result.success(adminService.feedbackStats());
    }

    @GetMapping("/doc-feedback")
    public Result<List<DocFeedbackVO>> docFeedback() {
        return Result.success(docFeedbackService.listAll());
    }

    @PutMapping("/doc-feedback/{id}")
    public Result updateDocFeedback(@PathVariable Long id, @RequestBody FeedbackStatusDTO dto) {
        docFeedbackService.updateStatus(id, dto);
        return Result.success();
    }

    @PutMapping("/feedback/{id}")
    public Result updateFeedback(@PathVariable Long id, @RequestBody FeedbackStatusDTO dto) {
        adminService.updateFeedback(id, dto);
        return Result.success();
    }

    @GetMapping("/system")
    public Result<Map<String, Object>> system() {
        return Result.success(adminService.system());
    }
}
