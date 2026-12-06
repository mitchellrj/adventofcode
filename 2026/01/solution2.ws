   
push(0);stack:cvp
   
label(0);stdin_reader_loop	
		getn			retrieve
			
jumpn(1) 

pop;stack:cvp   	
push(1)	   add   	
push(1)		 store;stack:1,cvp	   add;stack:nvp
 
 
jump(0)
  	
label(1);eof;stack:-1,eotp 

pop   
push(0)
  	 
label(2);counting_loop_start;stack:cvp,eotp			retrieve
	 			
jumpz(7) 	  	
copy(1);stack:cvp,cvp,eotp
  		
label(3);inner_counting_loop_start;stack:ccp,n,cvp,eotp;get_the_next_point_of_comparison   	 
push(2)	   add 
 dup 	  	  
copy(4);stack:eotp,ccp,ccp,n,cvp,eotp	  	sub
	 		 
jumpz(6);break 

pop;stack:ccp,n,cvp,eotp			retrieve;stack:c,ccp,n,cvp,eotp;cmp(c,n) 
 dup;stack:c,cccp,n,cvp,eotp 	  		
copy(3);stack:n,c,c,cccp,n,cvp,eotp	  	sub
	 	 	
jumpz(5);c=n;do_increment 

pop 

pop;stack:ccp,n,cvp,eotp
 
		
jump(3);keep_counting
  	 	
label(5);incrementer_sub;stack:0,c,ccp,n,cvp,eotp 

pop 

pop;stack:ccp,n,cvp,eotp 	  	 
copy(2)   	
push(1)	   add;stack:ctp,ccp,n,cvp,eotp			retrieve   	
push(1)	   add;stack:t,ctp,ccp,n,cvp,eotp		 store 

pop 

pop;stack:ctp,n,cvp,eotp   
push(0)		 store;write_zero_over_duplicate 

pop
 
		
jump(3);return_to_inner_loop
  		 
label(6);inner_loop_clean_up;stack:0,ccp,n,cvp,eotp 

pop 

pop
  			
label(7);outer_counting_loop_end;n,cvp,eotp 

pop   	 
push(2)	   add;stack:cvp,eotp 
 dup;stack:cvp,cvp,eotp 	  	 
copy(2);stack:eotp,cvp,cvp,eotp	  	sub
	 	   
jumpz(8);break 

pop;stack:cvp,eotp
 
 	 
jump(2);next_number
  	   
label(8);get_top_3;stack:0,1cp,eotp 

pop   												
push(4095)		 store 
	swap   	
push(1)	   add 
	swap;stack:0,1np,eotp		 store 
	swap   	
push(1)	   add 
	swap;stack:0,2cp,eotp		 store 
	swap   	
push(1)	   add 
	swap;stack:0,2np,eotp		 store 
	swap   	
push(1)	   add 
	swap;stack:0,3cp,eotp		 store 
	swap   	
push(1)	   add 
	swap;stack:0,3np,eotp		 store 

pop 

pop   
push(0);stack:cvp,eotp
  	  	
label(9);result_loop;stack:cnp,eotp			retrieve;stack:n,cnp,eotp
	 	 	 
jumpz(10);continue 
	swap   	
push(1)	   add			retrieve;stack:c,cvp,n,eotp;test_1st 	  		
copy(3)			retrieve;stack:1c,1cp,t,cvp,n,eotp 	  	 
copy(2) 
	swap	  	sub
			 		
jumpn(11);bigger_than_1st 

pop;stack:1cp,t,cvp,n,eotp;test_2nd   	 
push(2)	   add			retrieve 	  	 
copy(2) 
	swap	  	sub
				  
jumpn(12);bigger_than_2nd 

pop   	 
push(2)	   add			retrieve 	  	 
copy(2) 
	swap	  	sub
				 	
jumpn(13);bigger_than_3rd 

pop 

pop 

pop 
	swap;stack:n,cvp,eotp 

pop   	
push(1)	   add 
 dup 	  	 
copy(2)	  	sub
	 			 
jumpz(14);end_of_counter_table 

pop
 
	  	
jump(9);next
  	 	 
label(10);next_if_match 

pop   	 
push(2)	   add 
 dup 	  	 
copy(2)	  	sub
	 			 
jumpz(14) 

pop
 
	  	
jump(9);next
  	 		
label(11);first;stack:d,1cp,t,cvp,n,eotp 

pop;swap_2nd_to_3rd   	 
push(2)	   add			retrieve 
	swap   	 
push(2)	   add 
	swap		 store 

pop   	
push(1)	  	sub			retrieve 
	swap   	 
push(2)	   add 
	swap		 store;swap_1st_to_2nd 

pop   	 	
push(5)	  	sub			retrieve 
	swap   	 
push(2)	   add 
	swap		 store 

pop   	
push(1)	  	sub			retrieve 
	swap   	 
push(2)	   add 
	swap		 store;write_new_to_1st 

pop   		
push(3)	  	sub 
	swap		 store 

pop   	
push(1)	   add 	  	 
copy(2)		 store 

pop 

pop   	
push(1)	  	sub 
	swap
 
	 	 
jump(10)
  		  
label(12);second 

pop;swap_2nd_to_3rd			retrieve 
	swap   	 
push(2)	   add 
	swap		 store 

pop   	
push(1)	  	sub			retrieve 
	swap   	 
push(2)	   add 
	swap		 store;write_new_to_2nd 

pop   		
push(3)	  	sub 
	swap		 store 

pop   	
push(1)	   add 	  	 
copy(2)		 store 

pop 

pop   	
push(1)	  	sub 
	swap
 
	 	 
jump(10)
  		 	
label(13);third 

pop;write_new_to_3rd 
	swap		 store 

pop   	
push(1)	   add 	  	 
copy(2)		 store 

pop 

pop   	
push(1)	  	sub 
	swap
 
	 	 
jump(10)
  			 
label(14);output_results 

pop 

pop   	
push(1)	   add			retrieve 
	swap   	 
push(2)	   add			retrieve 
	swap   	 
push(2)	   add			retrieve 
	swap 

pop	  
mul	  
mul	
 	outn


exit