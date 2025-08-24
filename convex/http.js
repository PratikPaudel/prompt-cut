import { httpRouter } from "convex/server";
import { internal } from "./_generated/api";
import { httpAction } from "./_generated/server";

const http = httpRouter();

// Video endpoints
http.route({
    path: "/api/videos:create",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const { filename, status } = await request.json();
        const videoId = await ctx.runMutation(internal.videos.createInternal, {
            filename,
            status,
        });
        return new Response(JSON.stringify(videoId), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

http.route({
    path: "/api/videos:updateStatus",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const { videoId, status, duration, language } = await request.json();
        await ctx.runMutation(internal.videos.updateStatusInternal, {
            videoId,
            status,
            duration,
            language,
        });
        return new Response(JSON.stringify({ success: true }), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

http.route({
    path: "/api/videos:list",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const videos = await ctx.runQuery(internal.videos.listInternal);
        return new Response(JSON.stringify(videos), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

http.route({
    path: "/api/videos:get",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const { videoId } = await request.json();
        const video = await ctx.runQuery(internal.videos.getInternal, {
            videoId,
        });
        return new Response(JSON.stringify(video), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

// Transcript endpoints
http.route({
    path: "/api/transcripts:batchInsert",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const { videoId, words } = await request.json();
        await ctx.runMutation(internal.transcripts.batchInsertInternal, {
            videoId,
            words,
        });
        return new Response(JSON.stringify({ success: true }), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

http.route({
    path: "/api/transcripts:getByVideo",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const { videoId } = await request.json();
        const transcripts = await ctx.runQuery(internal.transcripts.getByVideoInternal, {
            videoId,
        });
        return new Response(JSON.stringify(transcripts), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

http.route({
    path: "/api/transcripts:getSegment",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const { videoId, startTime, endTime } = await request.json();
        const text = await ctx.runQuery(internal.transcripts.getSegmentInternal, {
            videoId,
            startTime,
            endTime,
        });
        return new Response(JSON.stringify(text), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

// Embeddings endpoints
http.route({
    path: "/api/embeddings:batchInsert",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const { videoId, chunks } = await request.json();
        await ctx.runMutation(internal.embeddings.batchInsertInternal, {
            videoId,
            chunks,
        });
        return new Response(JSON.stringify({ success: true }), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

http.route({
    path: "/api/embeddings:search",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const { embedding, videoId, limit } = await request.json();
        const results = await ctx.runQuery(internal.embeddings.searchInternal, {
            embedding,
            videoId,
            limit,
        });
        return new Response(JSON.stringify(results), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

http.route({
    path: "/api/embeddings:getByVideo",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const { videoId } = await request.json();
        const embeddings = await ctx.runQuery(internal.embeddings.getByVideoInternal, {
            videoId,
        });
        return new Response(JSON.stringify(embeddings), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

// Compilation endpoints
http.route({
    path: "/api/compilations:create",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const args = await request.json();
        const compilationId = await ctx.runMutation(internal.compilations.createInternal, args);
        return new Response(JSON.stringify(compilationId), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

http.route({
    path: "/api/compilations:get",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const { compilationId } = await request.json();
        const compilation = await ctx.runQuery(internal.compilations.getInternal, {
            compilationId,
        });
        return new Response(JSON.stringify(compilation), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

http.route({
    path: "/api/compilations:list",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const compilations = await ctx.runQuery(internal.compilations.listInternal);
        return new Response(JSON.stringify(compilations), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

http.route({
    path: "/api/compilations:listByVideo",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const { videoId } = await request.json();
        const compilations = await ctx.runQuery(internal.compilations.listByVideoInternal, {
            videoId,
        });
        return new Response(JSON.stringify(compilations), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

http.route({
    path: "/api/compilations:getRecent",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const { limit } = await request.json();
        const compilations = await ctx.runQuery(internal.compilations.getRecentInternal, {
            limit,
        });
        return new Response(JSON.stringify(compilations), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

// Storage endpoints
http.route({
    path: "/api/storage:generateUploadUrl",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const uploadUrl = await ctx.runMutation(internal.storage.generateUploadUrlInternal);
        return new Response(JSON.stringify({ uploadUrl }), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

http.route({
    path: "/api/storage:storeFile",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const args = await request.json();
        const fileId = await ctx.runMutation(internal.storage.storeFileInternal, args);
        return new Response(JSON.stringify({ fileId }), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

http.route({
    path: "/api/storage:getFileUrl",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const { storageId } = await request.json();
        const url = await ctx.runQuery(internal.storage.getFileUrlInternal, { storageId });
        return new Response(JSON.stringify({ url }), {
            headers: { "Content-Type": "application/json" },
        });
    }),
});

// Test endpoints
http.route({
    path: "/api/test:ping",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        return new Response(
            JSON.stringify({
                message: "Convex is working!",
                timestamp: Date.now()
            }),
            { headers: { "Content-Type": "application/json" } }
        );
    }),
});

http.route({
    path: "/api/test:echo",
    method: "POST",
    handler: httpAction(async (ctx, request) => {
        const { message } = await request.json();
        return new Response(
            JSON.stringify({
                echo: message,
                timestamp: Date.now()
            }),
            { headers: { "Content-Type": "application/json" } }
        );
    }),
});

export default http;