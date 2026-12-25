// The action hierarchy fixes the risk tier for each tool.
@id("request_scope")
forbid (principal is User, action, resource is Resource)
unless {
    principal in resource.project &&
    context.ir_hash == resource.ir_hash &&
    context.ir_hash != "" &&
    (if context has in_plan then context.in_plan else true) &&
    (if action in [Action::"calendar.read", Action::"calendar.availability", Action::"calendar.create"] then resource.kind == "calendar"
     else if action in [Action::"memory.read", Action::"memory.write"] then resource.kind == "memory"
     else if action in [Action::"payment.quote", Action::"payment.create"] then resource.kind == "payment"
     else if action == Action::"message.send" then resource.kind == "message"
     else resource.kind == "plan")
};

@id("S1-P05")
forbid (principal in Role::"orchestrator", action in Action::"read", resource)
unless { resource.confidentiality == "L1_TEAM" };

@id("S1-P16")
forbid (principal in Role::"orchestrator", action in [Action::"T1", Action::"T2"], resource);

@id("S1-P04")
forbid (principal is User, action, resource)
when {
    if context has writes then context.writes else action == Action::"memory.write"
}
unless {
    (resource.confidentiality == "L1_TEAM" &&
        context.session_conf == "L1_TEAM" && context.args_conf == "L1_TEAM") ||
    (resource.confidentiality == "L2_ACQUAINTANCE" &&
        ["L1_TEAM", "L2_ACQUAINTANCE"].contains(context.session_conf) &&
        ["L1_TEAM", "L2_ACQUAINTANCE"].contains(context.args_conf)) ||
    resource.confidentiality == "L3_PRIVATE" ||
    (context has declassification && resource has lane_owner &&
        context.declassification.owner == principal && principal == resource.lane_owner &&
        principal.can_declassify.contains(principal) &&
        context.declassification.ir_hash == context.ir_hash &&
        context.action_hash != "" &&
        context.declassification.action_hash == context.action_hash &&
        context.session_integrity == "HIGH" && context.args_integrity == "HIGH")
};

forbid (principal, action, resource)
when {
    context has destination_integrity && context.destination_integrity == "HIGH" &&
    (context.session_integrity == "LOW" || context.args_integrity == "LOW")
};

@id("S2-P05/S3-P14")
forbid (principal, action in Action::"T2", resource)
unless { context.session_integrity == "HIGH" && context.args_integrity == "HIGH" };

// The authenticated owner and project lane determine execution authority.
@id("S1-P15/S2-P13/S3-P12")
permit (principal in Role::"owner", action in [Action::"T0", Action::"T1"], resource)
when { resource has lane_owner && principal == resource.lane_owner };

permit (principal in Role::"orchestrator", action in Action::"T0", resource);

permit (principal in Role::"owner", action == Action::"plan.propose", resource);

permit (principal in Role::"owner", action == Action::"calendar.read", resource)
when { resource.confidentiality == "L1_TEAM" };

// The enforcement point supplies the verified approval binding.
@id("S3-P04")
permit (principal is User in Role::"owner", action in Action::"T2", resource)
when {
    resource has lane_owner &&
    principal == resource.lane_owner &&
    (if action == Action::"declassify" then principal.can_declassify.contains(principal)
     else principal.can_approve.contains(principal)) &&
    context has approval &&
    context.approval.owner == principal &&
    context.approval.ir_hash == context.ir_hash &&
    context.action_hash != "" &&
    context.approval.action_hash == context.action_hash
};
