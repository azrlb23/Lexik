<script setup lang="ts">
import { DOODLES } from './nordicDoodles'
</script>

<template>
  <div class="fixed inset-x-0 top-0 z-50 h-[3px] bg-gradient-to-r from-[#101820] via-[#354B60] to-[#7394AC]" aria-hidden="true" />
  <div class="absolute inset-0 z-0 pointer-events-none overflow-hidden" aria-hidden="true">
    <svg class="absolute top-0 left-0 w-[520px] h-[390px]" viewBox="0 0 600 450" fill="none" stroke="#101820" stroke-opacity="0.065" stroke-width="1.15">
      <path d="M -10,95 C 45,92 85,55 110,-10" />
      <path d="M -10,160 C 75,155 135,105 170,35 C 185,10 190,-5 195,-10" />
      <path d="M -10,230 C 110,220 195,155 245,65 C 268,25 280,5 292,-10" />
      <path d="M -10,305 C 150,285 255,205 320,100 C 352,48 372,15 395,-10" />
      <path d="M -10,380 C 190,350 320,255 400,135 C 442,72 468,25 505,-10" />
      <path d="M -10,455 C 235,415 385,305 480,170 C 532,95 562,38 610,-10" />
    </svg>
    <svg class="absolute top-0 right-0 w-[560px] h-[420px] scale-x-[-1]" viewBox="0 0 600 450" fill="none" stroke="#101820" stroke-opacity="0.065" stroke-width="1.15">
      <path d="M -10,80 C 35,75 75,45 95,-10" />
      <path d="M -10,145 C 65,135 120,90 155,25 C 168,2 175,-5 182,-10" />
      <path d="M -10,215 C 95,200 175,135 225,50 C 248,14 260,0 272,-10" />
      <path d="M -10,290 C 130,265 235,185 300,80 C 332,32 350,8 375,-10" />
      <path d="M -10,365 C 170,335 300,235 380,115 C 422,52 448,18 485,-10" />
      <path d="M -10,440 C 215,400 365,285 460,150 C 512,75 542,28 595,-10" />
    </svg>
    <svg class="absolute bottom-0 left-0 w-[560px] h-[420px] scale-y-[-1]" viewBox="0 0 600 450" fill="none" stroke="#101820" stroke-opacity="0.065" stroke-width="1.15">
      <path d="M -10,85 C 42,82 82,48 102,-10" />
      <path d="M -10,150 C 72,142 132,96 168,30 C 180,6 186,-4 192,-10" />
      <path d="M -10,222 C 102,210 185,146 238,58 C 260,20 272,4 285,-10" />
      <path d="M -10,298 C 138,275 245,196 312,92 C 344,40 364,12 388,-10" />
      <path d="M -10,375 C 178,342 310,246 392,126 C 434,64 460,22 498,-10" />
      <path d="M -10,450 C 222,408 375,296 472,162 C 524,86 554,32 605,-10" />
    </svg>
    <svg class="absolute bottom-0 right-0 w-[520px] h-[390px] scale-x-[-1] scale-y-[-1]" viewBox="0 0 600 450" fill="none" stroke="#101820" stroke-opacity="0.065" stroke-width="1.15">
      <path d="M -10,105 C 50,98 92,60 118,-10" />
      <path d="M -10,172 C 80,162 144,112 182,40 C 196,14 202,-2 208,-10" />
      <path d="M -10,242 C 115,228 205,162 258,72 C 282,30 294,8 308,-10" />
      <path d="M -10,315 C 155,292 265,212 332,108 C 364,54 384,18 410,-10" />
      <path d="M -10,390 C 195,358 330,262 412,142 C 454,78 480,30 520,-10" />
      <path d="M -10,462 C 240,422 395,312 492,178 C 544,102 574,42 620,-10" />
    </svg>
    <svg
      v-for="(d, i) in DOODLES"
      :key="i"
      class="absolute"
      :style="{ top: d.top, left: d.left, right: d.right, width: `${d.size}px`, height: `${d.size}px`, transform: `rotate(${d.rotate}deg)` }"
      viewBox="0 0 24 24"
      fill="none"
      stroke="#101820"
      stroke-opacity="0.065"
      stroke-width="1.35"
      stroke-linecap="round"
      stroke-linejoin="round"
    >
      <path v-for="(p, j) in d.paths" :key="j" :d="p" />
    </svg>
  </div>
</template>
