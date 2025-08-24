import { v } from "convex/values";
import { mutation, query, internalMutation, internalQuery } from "./_generated/server";

// Generate an upload URL for file storage
export const generateUploadUrl = mutation(async (ctx) => {
  return await ctx.storage.generateUploadUrl();
});

// Store file metadata after upload
export const storeFile = mutation({
  args: {
    storageId: v.string(),
    fileName: v.string(),
    fileType: v.string(),
    fileSize: v.number(),
    videoId: v.optional(v.id("videos")),
    compilationId: v.optional(v.id("compilations")),
    metadata: v.optional(v.any()),
  },
  handler: async (ctx, args) => {
    const fileId = await ctx.db.insert("files", {
      storageId: args.storageId,
      fileName: args.fileName,
      fileType: args.fileType,
      fileSize: args.fileSize,
      videoId: args.videoId,
      compilationId: args.compilationId,
      metadata: args.metadata,
      uploadedAt: Date.now(),
    });
    return fileId;
  },
});

// Get file URL by storage ID
export const getFileUrl = query({
  args: { storageId: v.string() },
  handler: async (ctx, args) => {
    return await ctx.storage.getUrl(args.storageId);
  },
});

// Get file metadata by ID
export const getFile = query({
  args: { fileId: v.id("files") },
  handler: async (ctx, args) => {
    const file = await ctx.db.get(args.fileId);
    if (file && file.storageId) {
      const url = await ctx.storage.getUrl(file.storageId);
      return { ...file, url };
    }
    return file;
  },
});

// List files for a compilation
export const listFilesByCompilation = query({
  args: { compilationId: v.id("compilations") },
  handler: async (ctx, args) => {
    const files = await ctx.db
      .query("files")
      .withIndex("by_compilation", (q) => q.eq("compilationId", args.compilationId))
      .collect();
    
    // Add URLs to each file
    return await Promise.all(
      files.map(async (file) => {
        const url = await ctx.storage.getUrl(file.storageId);
        return { ...file, url };
      })
    );
  },
});

// Delete a file
export const deleteFile = mutation({
  args: { fileId: v.id("files") },
  handler: async (ctx, args) => {
    const file = await ctx.db.get(args.fileId);
    if (file) {
      // Delete from storage
      await ctx.storage.delete(file.storageId);
      // Delete from database
      await ctx.db.delete(args.fileId);
    }
  },
});

// Internal versions for HTTP endpoints
export const generateUploadUrlInternal = internalMutation(async (ctx) => {
  return await ctx.storage.generateUploadUrl();
});

export const storeFileInternal = internalMutation({
  args: {
    storageId: v.string(),
    fileName: v.string(),
    fileType: v.string(),
    fileSize: v.number(),
    videoId: v.optional(v.id("videos")),
    compilationId: v.optional(v.id("compilations")),
    metadata: v.optional(v.any()),
  },
  handler: async (ctx, args) => {
    const fileId = await ctx.db.insert("files", {
      storageId: args.storageId,
      fileName: args.fileName,
      fileType: args.fileType,
      fileSize: args.fileSize,
      videoId: args.videoId,
      compilationId: args.compilationId,
      metadata: args.metadata,
      uploadedAt: Date.now(),
    });
    return fileId;
  },
});

export const getFileUrlInternal = internalQuery({
  args: { storageId: v.string() },
  handler: async (ctx, args) => {
    return await ctx.storage.getUrl(args.storageId);
  },
});