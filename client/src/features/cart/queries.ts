"use client";

import {useMutation, useQuery, useQueryClient} from "@tanstack/react-query";

import {addAllToCart, addToCart, getCart, removeCartItems, updateCartItem} from "./api";

export const cartKeys = {all: ["cart"] as const};

export function useCart(enabled = true) {
  return useQuery({queryKey: cartKeys.all, queryFn: getCart, enabled});
}

export function useAddToCart() {
  const queryClient = useQueryClient();
  return useMutation({mutationFn: addToCart, onSuccess: (cart) => queryClient.setQueryData(cartKeys.all, cart)});
}

export function useAddAllToCart() {
  const queryClient = useQueryClient();
  return useMutation({mutationFn: addAllToCart, onSuccess: (cart) => queryClient.setQueryData(cartKeys.all, cart)});
}

export function useUpdateCartItem() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({variantId, quantity}: {variantId: string; quantity: number}) => updateCartItem(variantId, {quantity}),
    onSuccess: (cart) => queryClient.setQueryData(cartKeys.all, cart),
  });
}

export function useRemoveCartItems() {
  const queryClient = useQueryClient();
  return useMutation({mutationFn: removeCartItems, onSuccess: (cart) => queryClient.setQueryData(cartKeys.all, cart)});
}
