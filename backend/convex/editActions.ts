import { v } from "convex/values";
import { mutation, query } from "./_generated/server";

export const create = mutation({
    args: {
        videoId: v.id("videos"),
        actionType: v.union(
            v.literal("cut"),
            v.literal("trim"),
            v.literal("filler_removal"),
            v.literal("caption_add"),
            v.literal("caption_style"),
            v.literal("export")
        ),
        parameters: v.object({
            startTime: v.optional(v.number()),
            endTime: v.optional(v.number()),
            segments: v.optional(v.array(v.object({
                start: v.number(),
                end: v.number(),
            }))),
            style: v.optional(v.object({
                fontFamily: v.optional(v.string()),
                fontSize: v.optional(v.number()),
                color: v.optional(v.string()),
                position: v.optional(v.string()),
            })),
            exportFormat: v.optional(v.string()),
            targetDuration: v.optional(v.number()),
        }),
    },
    handler: async (ctx, args) => {
        const editId = await ctx.db.insert("editActions", {
            videoId: args.videoId,
            actionType: args.actionType,
            parameters: args.parameters,
            status: "pending",
            createdAt: Date.now(),
        });
        return editId;
    },
});

export const getByVideo = query({
    args: { videoId: v.id("videos") },
    handler: async (ctx, args) => {
        return await ctx.db
            .query("editActions")
            .withIndex("by_video", (q) => q.eq("videoId", args.videoId))
            .order("desc")
            .collect();
    },
});

export const updateStatus = mutation({
    args: {
        id: v.id("editActions"),
        status: v.union(
            v.literal("pending"),
            v.literal("processing"),
            v.literal("complete"),
            v.literal("error")
        ),
        result: v.optional(v.object({
            outputPath: v.optional(v.string()),
            duration: v.optional(v.number()),
            message: v.optional(v.string()),
        })),
    },
    handler: async (ctx, args) => {
        const updateData: any = {
            status: args.status,
        };

        if (args.result) {
            updateData.result = args.result;
        }

        if (args.status === "complete" || args.status === "error") {
            updateData.completedAt = Date.now();
        }

        await ctx.db.patch(args.id, updateData);
    },
});

export const getPending = query({
    args: {},
    handler: async (ctx) => {
        return await ctx.db
            .query("editActions")
            .withIndex("by_status", (q) => q.eq("status", "pending"))
            .collect();
    },
});

export const deleteAction = mutation({
    args: { id: v.id("editActions") },
    handler: async (ctx, args) => {
        await ctx.db.delete(args.id);
    },
});
