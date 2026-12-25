// forbid-wins 픽스처: 두 정책이 같은 요청에 함께 걸리고, forbid가 결정한다.
@id("permit-owner")
permit (principal in Role::"owner", action, resource);

@id("forbid-low-integrity")
forbid (principal, action, resource)
when { context.session_integrity == "LOW" || context.args_integrity == "LOW" };
